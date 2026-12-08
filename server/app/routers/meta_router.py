from fastapi import APIRouter, Depends

from ..config import Settings, get_settings
from ..dependencies import Principal, get_zitadel, require_admin
from ..schemas.meta import MetaOut, StatusOut
from ..services.errors import ServiceError
from ..services.zitadel import ZitadelClient

router = APIRouter(prefix="/api/meta", tags=["meta"])


@router.get("", response_model=MetaOut)
def get_meta(
    _principal: Principal = Depends(require_admin),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> MetaOut:
    granted: list[str] = []
    readable = True
    try:
        grant = zitadel.get_project_grant()
        granted = sorted(str(key) for key in (grant.get("grantedRoleKeys") or []))
    except ServiceError:
        readable = False

    return MetaOut(
        orgId=settings.zitadel_org_id,
        orgName="MITSAI",
        projectId=settings.zitadel_project_id,
        projectName="MITSAI Internal APPs",
        ownerOrgId=settings.zitadel_owner_org_id,
        issuer=settings.zitadel_issuer.rstrip("/"),
        clientId=settings.zitadel_client_id,
        fullAdmin=settings.zitadel_project_admin,
        adminRoles=settings.admin_role_list,
        superAdminRole=settings.zitadel_super_admin_role,
        schoolAdminRole=settings.zitadel_school_admin_role,
        grantedRoleKeys=granted,
        botCanReadProject=readable,
        botCanWriteGrant=settings.zitadel_grant_write,
    )


@router.get("/status", response_model=StatusOut)
def get_status(
    _principal: Principal = Depends(require_admin),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> StatusOut:
    try:
        granted = zitadel.get_granted_role_keys()
    except ServiceError as exc:
        return StatusOut(ok=False, message=exc.message, grantedRoleKeys=[])
    return StatusOut(
        ok=True,
        message="Sistem log masuk berfungsi.",
        grantedRoleKeys=sorted(granted),
    )
