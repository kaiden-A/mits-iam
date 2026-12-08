from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DbSession

from ..config import Settings, get_settings
from ..database import get_db
from ..dependencies import Principal, get_zitadel, require_admin
from ..schemas.users import ActionOut, UserCreate, UserListOut, UserPublic, UserRolesIn, UserRolesOut
from ..services import user_services
from ..services.zitadel import ZitadelClient

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=UserListOut)
def list_users(
    q: str = Query(default="", max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    principal: Principal = Depends(require_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> UserListOut:
    users, total = user_services.list_users(
        db,
        zitadel,
        settings,
        query=q,
        offset=offset,
        limit=limit,
        include_apps=principal.is_super_admin,
    )
    return UserListOut(users=users, total=total, offset=offset, limit=limit)


@router.post("", response_model=UserPublic, status_code=201)
def create_user(
    payload: UserCreate,
    principal: Principal = Depends(require_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> UserPublic:
    return user_services.create_user(
        db,
        principal.user,
        payload,
        zitadel,
        settings,
        actor_is_super_admin=principal.is_super_admin,
    )


@router.get("/{user_id}", response_model=UserPublic)
def get_user(
    user_id: str,
    principal: Principal = Depends(require_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> UserPublic:
    return user_services.get_user(
        db,
        zitadel,
        settings,
        user_id,
        include_apps=principal.is_super_admin,
    )


@router.put("/{user_id}/roles", response_model=UserRolesOut)
def set_user_roles(
    user_id: str,
    payload: UserRolesIn,
    principal: Principal = Depends(require_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> UserRolesOut:
    return user_services.set_user_roles(
        db,
        principal.user,
        user_id,
        payload.roles,
        zitadel,
        settings,
        actor_is_super_admin=principal.is_super_admin,
    )


@router.post("/{user_id}/actions/{action}", response_model=ActionOut)
def user_action(
    user_id: str,
    action: str,
    principal: Principal = Depends(require_admin),
    db: DbSession = Depends(get_db),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> ActionOut:
    return user_services.user_action(db, principal.user, user_id, action, zitadel)
