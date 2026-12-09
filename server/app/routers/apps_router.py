from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DbSession

from ..config import Settings, get_settings
from ..database import get_db
from ..dependencies import Principal, get_zitadel, require_super_admin
from ..schemas.apps import AppCreate, AppListOut, AppPublic, AppSetup, AppUpdate
from ..services import app_services
from ..services.zitadel import ZitadelClient

router = APIRouter(prefix="/api/apps", tags=["apps"])


@router.get("", response_model=AppListOut)
def list_apps(
    _principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> AppListOut:
    apps, warning = app_services.sync_apps(db, zitadel, settings)
    return AppListOut(
        apps=[app_services.app_public(app) for app in apps],
        synced=warning is None,
        warning=warning,
    )


@router.post("/sync", response_model=AppListOut)
def sync_apps(
    _principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> AppListOut:
    apps, warning = app_services.sync_apps(db, zitadel, settings)
    return AppListOut(
        apps=[app_services.app_public(app) for app in apps],
        synced=warning is None,
        warning=warning,
    )


@router.post("", response_model=AppPublic, status_code=201)
def create_app(
    payload: AppCreate,
    principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> AppPublic:
    app = app_services.create_app(db, principal.user, payload, zitadel, settings)
    return app_services.app_public(app)


@router.get("/{app_id}", response_model=AppPublic)
def get_app(
    app_id: str,
    _principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
) -> AppPublic:
    return app_services.app_public(app_services.get_app(db, app_id))


@router.patch("/{app_id}", response_model=AppPublic)
def update_app(
    app_id: str,
    payload: AppUpdate,
    principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    zitadel: ZitadelClient = Depends(get_zitadel),
) -> AppPublic:
    app = app_services.get_app(db, app_id)
    updated = app_services.update_app(
        db, principal.user, app, payload, zitadel, settings
    )
    return app_services.app_public(updated)


@router.get("/{app_id}/setup", response_model=AppSetup)
def get_app_setup(
    app_id: str,
    _principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AppSetup:
    app = app_services.get_app(db, app_id)
    return app_services.setup(app, settings)
