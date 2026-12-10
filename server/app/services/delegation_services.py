"""Delegated role management for registered applications.

A registered app may grant a narrow set of roles on behalf of a signed-in
human. The app proves *who* is calling with that user's Zitadel access token;
IAM decides *what* they may do from their live Zitadel roles plus the app's
own delegation config.

IAM stays the only writer to Zitadel. Two writers that each send a full role
list would silently drop each other's changes, so child applications must
never hold a Zitadel token of their own.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from ..config import Settings
from ..models import RegisteredApp
from ..schemas.delegation import (
    DelegatedUser,
    DelegatedUserList,
    DelegationMe,
    RoleChangeOut,
)
from . import audit_services
from .errors import ForbiddenError, NotFoundError, ServiceError, UnauthorizedError
from .zitadel import ZitadelClient

SCAN_PAGE = 100
SCAN_LIMIT = 2000


@dataclass(frozen=True)
class AppCaller:
    """Any verified user token that belongs to a delegation-enabled app."""

    app: RegisteredApp
    user_id: str
    display_name: str
    email: str
    roles: list[str]

    @property
    def is_delegator(self) -> bool:
        return bool(set(self.roles) & set(self.app.delegator_role_keys or []))


@dataclass(frozen=True)
class DelegatedCaller(AppCaller):
    """A caller who is also allowed to change roles for this app."""


# --------------------------------------------------------------------- checks


def _blocked_roles(settings: Settings) -> set[str]:
    """Roles no child application may ever grant or revoke."""
    return set(settings.admin_role_list) | {settings.zitadel_super_admin_role}


def _eligible_roles(settings: Settings, app: RegisteredApp) -> set[str]:
    """Roles that mark someone as staff a delegated role may be applied to."""
    return set(settings.teacher_role_list) | set(app.delegator_role_keys or [])


def _manageable_roles(app: RegisteredApp, roles: list[str], settings: Settings) -> list[str]:
    if not (set(roles) & set(app.delegator_role_keys or [])):
        return []
    blocked = _blocked_roles(settings) | set(app.delegator_role_keys or [])
    return [key for key in (app.assignable_role_keys or []) if key not in blocked]


def _assert_role_allowed(app: RegisteredApp, role_key: str, settings: Settings) -> None:
    if role_key in _blocked_roles(settings):
        raise ForbiddenError("Jawatan pentadbir tidak boleh diurus melalui aplikasi.")
    if role_key in set(app.delegator_role_keys or []):
        raise ForbiddenError("Jawatan pemberi kuasa tidak boleh diberikan melalui aplikasi.")
    if role_key not in set(app.assignable_role_keys or []):
        raise ForbiddenError("Aplikasi ini tidak dibenarkan mengurus jawatan itu.")


# --------------------------------------------------------------------- resolve


def resolve_app(db: DbSession, claims: dict[str, Any]) -> RegisteredApp:
    """Find the app a token was issued to, from the token itself.

    The app never sends its own id in a header: a caller could claim to be any
    app. The client id inside the verified token is the only trustworthy
    source.
    """
    candidates = ZitadelClient.client_ids_from_claims(claims)
    # Zitadel puts EVERY app in the project into `aud`. Only `azp` / `client_id`
    # identifies the app a token was actually issued to. Match the candidates
    # in order instead of using an unordered `IN` query, which could select a
    # different app in the same project.
    for candidate in candidates:
        app = db.scalar(
            select(RegisteredApp).where(RegisteredApp.client_id == candidate)
        )
        if app is not None:
            return app
    raise UnauthorizedError("Token tidak dikaitkan dengan aplikasi berdaftar.")


def identify(
    zitadel: ZitadelClient, claims: dict[str, Any]
) -> tuple[str, dict[str, Any], list[str]]:
    user_id = str(claims.get("sub") or "").strip()
    if not user_id:
        raise UnauthorizedError("Token tidak sah.")
    try:
        profile = zitadel.get_user(user_id)
    except NotFoundError as exc:
        raise UnauthorizedError("Pengguna tidak dijumpai dalam direktori.") from exc
    if profile.get("isMachine"):
        raise UnauthorizedError("Token mesin tidak diterima.")
    # Live lookup, not the token claim: a revoked delegator must lose the power
    # immediately, not when their token happens to expire.
    roles = zitadel.get_user_roles(user_id)
    return user_id, profile, roles


def require_delegator(caller: AppCaller) -> DelegatedCaller:
    if not caller.app.assignable_role_keys or not caller.app.delegator_role_keys:
        raise ForbiddenError("Aplikasi ini tidak dibenarkan mengurus jawatan.")
    if not caller.is_delegator:
        raise ForbiddenError("Anda tidak mempunyai jawatan untuk mengurus jawatan pengguna.")
    return DelegatedCaller(
        app=caller.app,
        user_id=caller.user_id,
        display_name=caller.display_name,
        email=caller.email,
        roles=caller.roles,
    )


# ------------------------------------------------------------------------ read


def delegation_me(
    caller: AppCaller, settings: Settings
) -> DelegationMe:
    allowed = _manageable_roles(caller.app, caller.roles, settings)
    return DelegationMe(
        userId=caller.user_id,
        displayName=caller.display_name,
        email=caller.email,
        roles=list(caller.roles),
        appId=str(caller.app.id),
        appName=caller.app.name,
        canAssign=list(allowed),
        canRevoke=list(allowed),
    )


def _scan_users(zitadel: ZitadelClient, query: str) -> list[dict[str, Any]]:
    """Walk Zitadel until the query is exhausted.

    Zitadel cannot filter users by role, so the role filter has to happen in
    memory. School-sized directories make that cheap; the cap stops a runaway
    scan from turning one request into hundreds of upstream calls.
    """
    collected: list[dict[str, Any]] = []
    offset = 0
    while offset < SCAN_LIMIT:
        page, total = zitadel.list_users(query, offset=offset, limit=SCAN_PAGE)
        collected.extend(page)
        offset += SCAN_PAGE
        if len(page) < SCAN_PAGE or offset >= total:
            break
    return collected


def list_users(
    zitadel: ZitadelClient,
    settings: Settings,
    app: RegisteredApp,
    *,
    query: str,
    offset: int,
    limit: int,
) -> DelegatedUserList:
    candidates = _scan_users(zitadel, query)

    try:
        auths = zitadel.list_authorizations()
    except ServiceError:
        auths = []
    role_map = {item["userId"]: item["roles"] for item in auths if item.get("userId")}

    eligible = _eligible_roles(settings, app)
    rows: list[DelegatedUser] = []
    for user in candidates:
        roles = role_map.get(user["id"])
        if roles is None:
            try:
                roles = zitadel.get_user_roles(user["id"])
            except ServiceError:
                roles = []
        if eligible and not (set(roles) & eligible):
            continue
        rows.append(
            DelegatedUser(
                id=user["id"],
                displayName=user.get("displayName") or "Pengguna",
                email=user.get("email") or "",
                state=user.get("state") or "",
                roles=sorted(set(roles)),
            )
        )

    rows.sort(key=lambda row: row.displayName.lower())
    return DelegatedUserList(
        users=rows[offset : offset + limit],
        total=len(rows),
        offset=offset,
        limit=limit,
    )


# ----------------------------------------------------------------------- write


def apply_role(current: list[str], role_key: str, *, assign: bool) -> list[str]:
    """Add or remove one role, leaving every other role untouched.

    Named operations like this are the whole point of the delegated API: a
    caller can never send a full role list and silently drop a role it did not
    know about.
    """
    desired = set(current)
    if assign:
        desired.add(role_key)
    else:
        desired.discard(role_key)
    return sorted(desired)


def change_role(
    db: DbSession,
    caller: DelegatedCaller,
    zitadel: ZitadelClient,
    settings: Settings,
    *,
    user_id: str,
    role_key: str,
    assign: bool,
) -> RoleChangeOut:
    _assert_role_allowed(caller.app, role_key, settings)

    try:
        target = zitadel.get_user(user_id)
    except NotFoundError as exc:
        raise NotFoundError("Pengguna tidak dijumpai.") from exc
    if target.get("isMachine"):
        raise NotFoundError("Pengguna tidak dijumpai.")

    # Fresh read: granting and revoking are computed from the current set, and
    # a 30 second stale answer would erase whatever changed in between.
    current = zitadel.get_user_roles(user_id, fresh=True)

    eligible = _eligible_roles(settings, caller.app)
    if eligible and not (set(current) & eligible):
        raise ForbiddenError("Pengguna itu bukan kakitangan yang layak.")

    desired = apply_role(current, role_key, assign=assign)
    new_roles = desired
    changed = new_roles != sorted(current)

    if changed:
        zitadel.set_user_roles(user_id, new_roles)
        audit_services.record(
            db,
            None,
            action="user.roles.assign" if assign else "user.roles.revoke",
            target_type="user",
            target_id=user_id,
            target_name=target.get("displayName") or "",
            actor_name=caller.display_name,
            actor_email=caller.email,
            meta={
                "via": "delegated",
                "appId": str(caller.app.id),
                "appName": caller.app.name,
                "role": role_key,
                "before": sorted(current),
                "after": new_roles,
            },
        )

    return RoleChangeOut(
        userId=user_id,
        displayName=target.get("displayName") or "",
        role=role_key,
        assigned=role_key in new_roles,
        changed=changed,
        roles=new_roles,
    )
