from dataclasses import dataclass
from functools import lru_cache

from fastapi import Depends, Request
from sqlalchemy.orm import Session as DbSession

from .config import Settings, get_settings
from .database import get_db
from .models import User
from .services import auth_services, delegation_services
from .services.errors import ForbiddenError, UnauthorizedError
from .services.zitadel import ZitadelClient, ZitadelError, build_zitadel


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


# --------------------------------------------------------------- delegated API


def require_app_token(
    request: Request,
    db: DbSession = Depends(get_db),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> delegation_services.AppCaller:
    """Authenticate a child application by the signed-in user's token.

    Only ``Authorization: Bearer`` is accepted. The console session cookie is
    deliberately ignored here so a browser session can never drive the
    delegated endpoints, and a user token can never drive the console.
    """
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        raise UnauthorizedError("Token akses diperlukan.")
    try:
        claims = zitadel.verify_access_token(token)
    except ZitadelError as exc:
        raise UnauthorizedError("Token akses tidak sah.") from exc

    app = delegation_services.resolve_app(db, claims)
    user_id, profile, roles = delegation_services.identify(zitadel, claims)
    return delegation_services.AppCaller(
        app=app,
        user_id=user_id,
        display_name=profile.get("displayName") or "Pengguna",
        email=profile.get("email") or "",
        roles=roles,
    )


def require_delegate(
    caller: delegation_services.AppCaller = Depends(require_app_token),
) -> delegation_services.DelegatedCaller:
    return delegation_services.require_delegator(caller)
