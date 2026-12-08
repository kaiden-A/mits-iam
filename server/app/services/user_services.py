from sqlalchemy.orm import Session as DbSession

from ..config import Settings
from ..models import User
from ..schemas.users import ActionOut, UserCreate, UserPublic, UserRolesOut
from . import app_services, audit_services
from .errors import ForbiddenError, NotFoundError, ServiceError
from .zitadel import ZitadelClient


def _guard_super_admin_role(
    role_keys: list[str], *, actor_is_super_admin: bool, settings: Settings
) -> None:
    if settings.zitadel_super_admin_role in role_keys and not actor_is_super_admin:
        raise ForbiddenError(
            "Hanya Super Admin boleh memberikan jawatan Super Admin."
        )


def _public(
    db: DbSession,
    zitadel: ZitadelClient,
    settings: Settings,
    user: dict,
    roles: list[str],
    apps: list,
) -> UserPublic:
    return UserPublic(
        id=user["id"],
        username=user.get("username") or "",
        loginName=user.get("loginName") or "",
        displayName=user.get("displayName") or "Pengguna",
        email=user.get("email") or "",
        state=user.get("state") or "",
        roles=sorted(set(roles)),
        apps=app_services.compute_access(apps, roles),
        createdAt=user.get("createdAt"),
    )


def list_users(
    db: DbSession,
    zitadel: ZitadelClient,
    settings: Settings,
    *,
    query: str,
    offset: int,
    limit: int,
    include_apps: bool,
) -> tuple[list[UserPublic], int]:
    users, total = zitadel.list_users(query, offset=offset, limit=limit)
    apps = app_services.sync_apps(db, zitadel, settings)[0] if include_apps else []

    try:
        auths = zitadel.list_authorizations()
    except ServiceError:
        auths = []
    role_map = {item["userId"]: item["roles"] for item in auths if item.get("userId")}

    result: list[UserPublic] = []
    for user in users:
        roles = role_map.get(user["id"])
        if roles is None:
            # The authorization list can be scoped to the caller's org; fall
            # back to the authoritative per-user grant for this page.
            try:
                roles = zitadel.get_user_roles(user["id"])
            except ServiceError:
                roles = []
        result.append(_public(db, zitadel, settings, user, roles, apps))
    return result, total


def get_user(
    db: DbSession,
    zitadel: ZitadelClient,
    settings: Settings,
    user_id: str,
    *,
    include_apps: bool,
) -> UserPublic:
    user = zitadel.get_user(user_id)
    if user.get("isMachine"):
        raise NotFoundError("Pengguna tidak dijumpai.")
    roles = zitadel.get_user_roles(user_id)
    apps = app_services.sync_apps(db, zitadel, settings)[0] if include_apps else []
    return _public(db, zitadel, settings, user, roles, apps)


def create_user(
    db: DbSession,
    actor: User,
    payload: UserCreate,
    zitadel: ZitadelClient,
    settings: Settings,
    *,
    actor_is_super_admin: bool,
) -> UserPublic:
    role_keys = app_services.validate_role_keys(zitadel, payload.roles) if payload.roles else []
    _guard_super_admin_role(
        role_keys, actor_is_super_admin=actor_is_super_admin, settings=settings
    )
    user_id = zitadel.create_user(name=payload.name, email=str(payload.email))
    if role_keys:
        zitadel.set_user_roles(user_id, role_keys)

    audit_services.record(
        db,
        actor,
        action="user.create",
        target_type="user",
        target_id=user_id,
        target_name=payload.name,
        meta={"email": str(payload.email), "roles": role_keys},
    )
    return get_user(
        db, zitadel, settings, user_id, include_apps=actor_is_super_admin
    )


def set_user_roles(
    db: DbSession,
    actor: User,
    user_id: str,
    roles: list[str],
    zitadel: ZitadelClient,
    settings: Settings,
    *,
    actor_is_super_admin: bool,
) -> UserRolesOut:
    role_keys = app_services.validate_role_keys(zitadel, roles)
    _guard_super_admin_role(
        role_keys, actor_is_super_admin=actor_is_super_admin, settings=settings
    )
    before = zitadel.get_user_roles(user_id)
    zitadel.set_user_roles(user_id, role_keys)
    audit_services.record(
        db,
        actor,
        action="user.roles.update",
        target_type="user",
        target_id=user_id,
        target_name="",
        meta={"before": before, "after": role_keys},
    )
    user = get_user(
        db, zitadel, settings, user_id, include_apps=actor_is_super_admin
    )
    return UserRolesOut(userId=user_id, roles=user.roles, apps=user.apps)


def user_action(
    db: DbSession,
    actor: User,
    user_id: str,
    action: str,
    zitadel: ZitadelClient,
) -> ActionOut:
    if action == "reset_password":
        zitadel.send_password_reset(user_id)
        message = "E-mel tetapan semula kata laluan telah dihantar."
    elif action in {"deactivate", "reactivate", "lock", "unlock"}:
        zitadel.set_user_state(user_id, action)
        message = "Status pengguna telah dikemas kini."
    else:
        raise NotFoundError("Tindakan pengguna tidak dijumpai.")

    audit_services.record(
        db,
        actor,
        action=f"user.{action}",
        target_type="user",
        target_id=user_id,
        target_name="",
    )
    return ActionOut(ok=True, message=message)
