import hmac
import logging
import time
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session as DbSession

from ..config import Settings, get_settings
from ..database import get_db
from ..dependencies import get_zitadel, require_user
from ..schemas.auth import LogoutResponse, MeOut
from ..services import auth_services, security
from ..services.errors import ServiceError
from ..services.zitadel import ZitadelClient, ZitadelError
from ..utils import local_path

router = APIRouter(prefix="/api/auth", tags=["auth"])

log = logging.getLogger(__name__)

ALLOWED_PROMPTS = {"login", "create", "select_account"}


def _failure(settings: Settings, code: str) -> RedirectResponse:
    query = urlencode({"error": code})
    return RedirectResponse(f"{settings.app_url.rstrip('/')}/login?{query}", status_code=302)


def _clear_oauth(response: RedirectResponse, settings: Settings) -> RedirectResponse:
    security.clear_cookie(response, security.OAUTH_COOKIE, settings=settings)
    return response


def _start_login(
    request: Request,
    settings: Settings,
    zitadel: ZitadelClient,
    db: DbSession,
) -> RedirectResponse:
    prompt = (request.query_params.get("prompt") or "").strip().lower()
    next_path = local_path(request.query_params.get("next"), default="/")

    if prompt not in ALLOWED_PROMPTS:
        token = request.cookies.get(settings.session_cookie_name)
        if auth_services.session_user(db, token, settings=settings) is not None:
            return RedirectResponse(next_path, status_code=302)

    verifier, challenge = security.create_pkce_pair()
    state, nonce = security.new_state_nonce()
    payload = {
        "state": state,
        "nonce": nonce,
        "code_verifier": verifier,
        "next": next_path,
        "iat": int(time.time()),
    }
    login_hint = (request.query_params.get("login_hint") or "").strip()[:320] or None
    try:
        authorize_url = zitadel.authorize_url(
            state=state,
            nonce=nonce,
            code_challenge=challenge,
            redirect_uri=settings.zitadel_redirect_uri,
            login_hint=login_hint,
            prompt=prompt if prompt in ALLOWED_PROMPTS else None,
        )
    except ZitadelError:
        return _failure(settings, "idp_unavailable")

    response = RedirectResponse(authorize_url, status_code=302)
    security.set_cookie(
        response,
        security.OAUTH_COOKIE,
        security.sign_payload(payload, settings.app_secret),
        settings=settings,
        max_age=security.OAUTH_COOKIE_MAX_AGE,
    )
    return response


@router.get("/login")
def login_get(
    request: Request,
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> RedirectResponse:
    return _start_login(request, settings, zitadel, db)


@router.post("/login")
def login_post(
    request: Request,
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> RedirectResponse:
    return _start_login(request, settings, zitadel, db)


@router.get("/callback")
def callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> RedirectResponse:
    payload = security.unsign_payload(
        request.cookies.get(security.OAUTH_COOKIE),
        settings.app_secret,
        max_age=security.OAUTH_COOKIE_MAX_AGE,
    )

    if error:
        return _clear_oauth(_failure(settings, "access_denied"), settings)
    if (
        payload is None
        or not code
        or not state
        or not hmac.compare_digest(str(payload.get("state", "")), state)
    ):
        return _clear_oauth(_failure(settings, "invalid_state"), settings)

    verifier = str(payload.get("code_verifier") or "")
    nonce = str(payload.get("nonce") or "")
    if not verifier or not nonce:
        return _clear_oauth(_failure(settings, "invalid_state"), settings)

    try:
        tokens = zitadel.exchange_code(
            code=code,
            code_verifier=verifier,
            redirect_uri=settings.zitadel_redirect_uri,
        )
    except ZitadelError:
        return _clear_oauth(_failure(settings, "token_exchange_failed"), settings)

    id_token = tokens.get("id_token")
    if not isinstance(id_token, str) or not id_token:
        return _clear_oauth(_failure(settings, "invalid_token"), settings)
    try:
        claims = zitadel.verify_id_token(id_token, nonce=nonce)
    except ZitadelError:
        return _clear_oauth(_failure(settings, "invalid_token"), settings)

    # The project is owned by another org and granted to MITSAI. The org scope
    # asks Zitadel to authenticate against MITSAI; the resource-owner claim is
    # the enforcement check.
    resource_owner = str(claims.get("urn:zitadel:iam:user:resourceowner:id") or "")
    if resource_owner and resource_owner != settings.zitadel_org_id:
        log.warning(
            "login org mismatch: expected=%s got=%s subject=%s",
            settings.zitadel_org_id,
            resource_owner,
            claims.get("sub"),
        )
        return _clear_oauth(_failure(settings, "forbidden_org"), settings)
    if not resource_owner:
        # The org scope is the primary gate. Keep the flow working if this
        # Zitadel app does not assert the resource-owner claim in the ID token.
        log.warning("login org claim missing; org scope enforced by Zitadel")

    roles = auth_services.roles_from_claims(claims)
    if not auth_services.has_admin_role(roles, settings):
        return _clear_oauth(_failure(settings, "forbidden"), settings)

    try:
        user = auth_services.upsert_user_from_claims(db, claims, roles)
        token = auth_services.create_session(
            db,
            user,
            settings=settings,
            user_agent=request.headers.get("user-agent"),
            ip=request.client.host if request.client else None,
        )
    except ServiceError as exc:
        code = "invalid_token" if exc.status_code == 401 else "forbidden"
        return _clear_oauth(_failure(settings, code), settings)

    response = RedirectResponse(local_path(str(payload.get("next"))), status_code=302)
    security.set_cookie(
        response,
        settings.session_cookie_name,
        token,
        settings=settings,
        max_age=settings.session_ttl_hours * 3600,
    )
    security.clear_cookie(response, security.OAUTH_COOKIE, settings=settings)
    return response


@router.get("/me", response_model=MeOut)
def me(
    user=Depends(require_user),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> MeOut:
    roles = zitadel.get_user_roles(user.zitadel_sub or "")
    return auth_services.me_out(user, roles, settings)


@router.post("/logout")
def logout(
    request: Request,
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> JSONResponse:
    token = request.cookies.get(settings.session_cookie_name)
    auth_services.revoke_session(db, token)
    try:
        logout_url = zitadel.end_session_url(
            post_logout_redirect_uri=settings.zitadel_post_logout_uri
        )
    except ZitadelError:
        logout_url = None
    response = JSONResponse(LogoutResponse(logoutUrl=logout_url).model_dump())
    security.clear_cookie(response, settings.session_cookie_name, settings=settings)
    return response
