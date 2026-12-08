from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DbSession

from ..database import get_db
from ..dependencies import Principal, get_zitadel, require_admin, require_super_admin
from ..schemas.roles import RoleCreate, RoleCreateOut, RoleListOut, RoleSyncOut
from ..services import role_services
from ..services.zitadel import ZitadelClient

router = APIRouter(prefix="/api/roles", tags=["roles"])


@router.get("", response_model=RoleListOut)
def list_roles(
    principal: Principal = Depends(require_admin),
    db: DbSession = Depends(get_db),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> RoleListOut:
    return role_services.list_roles(
        db, zitadel, include_apps=principal.is_super_admin
    )


@router.post("", response_model=RoleCreateOut, status_code=201)
def create_role(
    payload: RoleCreate,
    principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> RoleCreateOut:
    return role_services.create_role(db, principal.user, payload, zitadel)


@router.post("/sync-grant", response_model=RoleSyncOut)
def sync_grant(
    principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> RoleSyncOut:
    return role_services.sync_grant(db, principal.user, zitadel)


@router.delete("/{key}")
def delete_role(
    key: str,
    principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> dict[str, bool]:
    role_services.delete_role(db, principal.user, key, zitadel)
    return {"ok": True}
