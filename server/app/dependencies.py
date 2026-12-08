from dataclasses import dataclass
from functools import lru_cache

from fastapi import Depends, Request
from sqlalchemy.orm import Session as DbSession

from .config import Settings, get_settings
from .database import get_db
from .models import User
from .services import auth_services
from .services.errors import ForbiddenError, UnauthorizedError
from .services.zitadel import ZitadelClient, build_zitadel


@dataclass(frozen=True)
class Principal:
    user: User
    roles: list[str]
    is_admin: bool
    is_super_admin: bool


@lru_cache(maxsize=2)
def _zitadel_client() -> ZitadelClient:
    return build_zitadel(get_settings())


def get_zitadel() -> ZitadelClient:
    return _zitadel_client()


def require_user(
    request: Request,
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    token = request.cookies.get(settings.session_cookie_name)
    user = auth_services.session_user(db, token, settings=settings)
    if user is None:
        raise UnauthorizedError("Sesi tamat. Sila log masuk semula.")
    return user


def require_admin(
    user: User = Depends(require_user),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> Principal:
    roles = zitadel.get_user_roles(user.zitadel_sub or "")
    if not auth_services.has_admin_role(roles, settings):
        raise ForbiddenError("Akaun anda tiada akses ke konsol IAM.")
    return Principal(
        user=user,
        roles=roles,
        is_admin=True,
        is_super_admin=auth_services.has_super_admin(roles, settings),
    )


def require_super_admin(principal: Principal = Depends(require_admin)) -> Principal:
    if not principal.is_super_admin:
        raise ForbiddenError("Hanya Super Admin boleh melakukan tindakan ini.")
    return principal
