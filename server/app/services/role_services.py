import json
from functools import lru_cache
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from ..models import RegisteredApp, Role, User
from ..schemas.roles import RoleCreate, RoleCreateOut, RoleListOut, RolePublic, RoleSyncOut
from ..utils import ROLE_KEY_RE, role_key, to_ms
from . import audit_services
from .errors import (
    ConflictError,
    ForbiddenError,
    InvalidError,
    NotFoundError,
    ServiceError,
)
from .zitadel import ZitadelClient

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "role_seed.json"

GRANT_HELP = "Jawatan ini belum tersedia untuk pengguna. Hubungi pentadbir sistem."


@lru_cache(maxsize=1)
def _seed_entries() -> dict[str, dict]:
    try:
        rows = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {row["key"]: row for row in rows if isinstance(row, dict) and row.get("key")}


def ensure_seed(db: DbSession) -> None:
    seed = _seed_entries()
    changed = False
    for key, entry in seed.items():
        display_name = entry.get("displayName") or key.replace("_", " ").title()
        group = entry.get("group") or ""
        description = entry.get("description") or ""
        role = db.get(Role, key)
        if role is None:
            db.add(
                Role(
                    key=key,
                    display_name=display_name,
                    group=group,
                    description=description,
                    is_granted=False,
                )
            )
            changed = True
        elif (
            role.display_name != display_name
            or role.group != group
            or role.description != description
        ):
            role.display_name = display_name
            role.group = group
            role.description = description
            changed = True
    if changed:
        db.commit()


def _sync_grant(
    db: DbSession, zitadel: ZitadelClient
) -> tuple[list[str], str | None]:
    try:
        granted = zitadel.get_granted_role_keys()
    except ServiceError as exc:
        return [], exc.message

    granted_set = set(granted)
    seed = _seed_entries()
    for key in granted:
        if db.get(Role, key) is None:
            entry = seed.get(key, {})
            db.add(
                Role(
                    key=key,
                    display_name=entry.get("displayName") or key.replace("_", " ").title(),
                    group=entry.get("group") or "",
                    description=entry.get("description") or "",
                    is_granted=True,
                )
            )

    roles = list(db.scalars(select(Role)).all())
    for role in roles:
        role.is_granted = role.key in granted_set
    db.commit()

    missing = sorted(role.key for role in roles if not role.is_granted)
    warning = None
    if missing:
        warning = f"Jawatan {', '.join(missing)} belum tersedia. Hubungi pentadbir sistem."
    return granted, warning


def _auths(zitadel: ZitadelClient) -> list[dict]:
    try:
        return zitadel.list_authorizations()
    except ServiceError:
        return []


def _role_public(
    role: Role,
    auths: list[dict],
    apps: list[RegisteredApp],
) -> RolePublic:
    assigned = sum(1 for auth in auths if role.key in (auth.get("roles") or []))
    app_names = [app.name for app in apps if role.key in (app.allowed_role_keys or [])]
    return RolePublic(
        key=role.key,
        displayName=role.display_name,
        group=role.group or "",
        description=role.description or "",
        isGranted=role.is_granted,
        assignedUsers=assigned,
        apps=app_names,
        createdAt=to_ms(role.created_at),
    )


def list_roles(
    db: DbSession, zitadel: ZitadelClient, *, include_apps: bool
) -> RoleListOut:
    ensure_seed(db)
    granted, warning = _sync_grant(db, zitadel)
    apps = list(db.scalars(select(RegisteredApp)).all()) if include_apps else []
    auths = _auths(zitadel)
    roles = list(
        db.scalars(
            select(Role).order_by(Role.group.asc(), Role.display_name.asc())
        ).all()
    )
    return RoleListOut(
        roles=[_role_public(role, auths, apps) for role in roles],
        grantedRoleKeys=sorted(granted),
        grantWarning=warning,
    )


def create_role(
    db: DbSession,
    actor: User,
    payload: RoleCreate,
    zitadel: ZitadelClient,
) -> RoleCreateOut:
    key = role_key(payload.key)
    if not ROLE_KEY_RE.match(key):
        raise InvalidError("Kunci jawatan mesti huruf kecil, nombor dan garis bawah (2-64 aksara).")
    if db.get(Role, key) is not None:
        raise ConflictError("Jawatan itu sudah wujud dalam katalog.")

    try:
        zitadel.add_project_role(key, payload.displayName.strip(), payload.group.strip())
    except ConflictError as exc:
        raise ConflictError(
            "Jawatan itu sudah wujud. Gunakan nama atau ID lain."
        ) from exc

    role = Role(
        key=key,
        display_name=payload.displayName.strip(),
        group=payload.group.strip(),
        description=payload.description.strip(),
        is_granted=False,
    )
    db.add(role)
    db.commit()

    grant_synced = False
    warning: str | None = None
    try:
        granted = zitadel.get_granted_role_keys()
        if key not in granted:
            zitadel.update_project_grant(sorted(set(granted) | {key}))
        grant_synced = True
    except ForbiddenError:
        warning = GRANT_HELP
    except ServiceError as exc:
        warning = exc.message

    role.is_granted = grant_synced
    db.commit()
    db.refresh(role)

    apps = list(db.scalars(select(RegisteredApp)).all())
    audit_services.record(
        db,
        actor,
        action="role.create",
        target_type="role",
        target_id=role.key,
        target_name=role.display_name,
        meta={"grantSynced": grant_synced},
    )
    return RoleCreateOut(
        role=_role_public(role, [], apps),
        grantSynced=grant_synced,
        warning=warning,
    )


def sync_grant(db: DbSession, actor: User, zitadel: ZitadelClient) -> RoleSyncOut:
    ensure_seed(db)
    roles = list(db.scalars(select(Role)).all())
    keys = sorted({role.key for role in roles})
    synced = False
    warning: str | None = None
    try:
        zitadel.update_project_grant(keys)
        synced = True
    except ForbiddenError:
        warning = GRANT_HELP
    except ServiceError as exc:
        warning = exc.message

    if synced:
        granted, warning = _sync_grant(db, zitadel)
    else:
        granted = []

    audit_services.record(
        db,
        actor,
        action="role.grant_sync",
        target_type="role",
        target_id="",
        target_name="Grant MITSAI",
        meta={"synced": synced, "keys": keys},
    )
    return RoleSyncOut(grantedRoleKeys=sorted(granted), synced=synced, warning=warning)


def delete_role(
    db: DbSession,
    actor: User,
    key: str,
    zitadel: ZitadelClient,
) -> None:
    role = db.get(Role, key)
    if role is None:
        raise NotFoundError("Jawatan tidak dijumpai.")

    auths = _auths(zitadel)
    assigned = sum(1 for auth in auths if key in (auth.get("roles") or []))
    if assigned:
        raise ConflictError(
            f"Jawatan ini masih diberikan kepada {assigned} pengguna. Tarik balik akses mereka dahulu."
        )

    granted = zitadel.get_granted_role_keys()
    if key in granted:
        try:
            zitadel.update_project_grant([item for item in granted if item != key])
        except ForbiddenError as exc:
            raise ForbiddenError(
                "Akses pentadbir tidak mencukupi untuk mengubah jawatan ini. "
                "Hubungi pentadbir sistem."
            ) from exc

    zitadel.remove_project_role(key)
    db.delete(role)
    db.commit()
    audit_services.record(
        db,
        actor,
        action="role.delete",
        target_type="role",
        target_id=key,
        target_name=role.display_name,
    )
