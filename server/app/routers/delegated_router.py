from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DbSession

from ..config import Settings, get_settings
from ..database import get_db
from ..dependencies import get_zitadel, require_app_token, require_delegate
from ..schemas.delegation import DelegatedUserList, DelegationMe, RoleChangeOut
from ..services import delegation_services
from ..services.zitadel import ZitadelClient

router = APIRouter(prefix="/api/delegated", tags=["delegated"])


@router.get("/me", response_model=DelegationMe)
def delegation_me(
    caller: delegation_services.AppCaller = Depends(require_app_token),
    settings: Settings = Depends(get_settings),
) -> DelegationMe:
    """What the calling user may do from inside this application."""
    return delegation_services.delegation_me(caller, settings)


@router.get("/users", response_model=DelegatedUserList)
def list_users(
    q: str = Query(default="", max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    caller: delegation_services.DelegatedCaller = Depends(require_delegate),
    zitadel: ZitadelClient = Depends(get_zitadel),
    settings: Settings = Depends(get_settings),
) -> DelegatedUserList:
    return delegation_services.list_users(
        zitadel,
        settings,
        caller.app,
        query=q,
        offset=offset,
        limit=limit,
    )


@router.post("/users/{user_id}/roles/{role_key}", response_model=RoleChangeOut)
def assign_role(
    user_id: str,
    role_key: str,
    caller: delegation_services.DelegatedCaller = Depends(require_delegate),
    db: DbSession = Depends(get_db),
    zitadel: ZitadelClient = Depends(get_zitadel),
    settings: Settings = Depends(get_settings),
) -> RoleChangeOut:
    return delegation_services.change_role(
        db,
        caller,
        zitadel,
        settings,
        user_id=user_id,
        role_key=role_key,
        assign=True,
    )


@router.delete("/users/{user_id}/roles/{role_key}", response_model=RoleChangeOut)
def revoke_role(
    user_id: str,
    role_key: str,
    caller: delegation_services.DelegatedCaller = Depends(require_delegate),
    db: DbSession = Depends(get_db),
    zitadel: ZitadelClient = Depends(get_zitadel),
    settings: Settings = Depends(get_settings),
) -> RoleChangeOut:
    return delegation_services.change_role(
        db,
        caller,
        zitadel,
        settings,
        user_id=user_id,
        role_key=role_key,
        assign=False,
    )
