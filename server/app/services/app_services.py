from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from ..config import Settings
from ..models import RegisteredApp, User
from ..schemas.apps import AppCreate, AppPublic, AppSetup, AppUpdate
from ..schemas.users import AppAccess
from ..utils import slugify, to_ms
from . import audit_services
from .errors import InvalidError, NotFoundError, ServiceError, UpstreamError
from .zitadel import ZitadelClient

ROLE_CLAIM = "urn:zitadel:iam:org:project:roles"


def _unique_slug(db: DbSession, name: str, *, exclude: UUID | None = None) -> str:
    base = slugify(name, fallback="aplikasi")
    candidate = base
    counter = 2
    while True:
        row = db.scalar(select(RegisteredApp).where(RegisteredApp.slug == candidate))
        if row is None or (exclude is not None and row.id == exclude):
            return candidate
        candidate = f"{base}-{counter}"
        counter += 1


def app_public(app: RegisteredApp) -> AppPublic:
    return AppPublic(
        id=str(app.id),
        zitadelAppId=app.zitadel_app_id,
        clientId=app.client_id,
        name=app.name,
        slug=app.slug,
        description=app.description or "",
        allowedRoleKeys=list(app.allowed_role_keys or []),
        assignableRoleKeys=list(app.assignable_role_keys or []),
        delegatorRoleKeys=list(app.delegator_role_keys or []),
        redirectUris=list(app.redirect_uris or []),
        postLogoutRedirectUris=list(app.post_logout_redirect_uris or []),
        status=app.status,
        isConsole=app.is_console,
        createdAt=to_ms(app.created_at),
        updatedAt=to_ms(app.updated_at),
    )


def all_apps(db: DbSession) -> list[RegisteredApp]:
    return list(
        db.scalars(
            select(RegisteredApp).order_by(
                RegisteredApp.is_console.desc(), RegisteredApp.name.asc()
            )
        ).all()
    )


def get_app(db: DbSession, app_id: str) -> RegisteredApp:
    try:
        parsed = UUID(app_id)
    except ValueError as exc:
        raise NotFoundError("Aplikasi tidak dijumpai.") from exc
    app = db.get(RegisteredApp, parsed)
    if app is None:
        raise NotFoundError("Aplikasi tidak dijumpai.")
    return app


def validate_role_keys(zitadel: ZitadelClient, role_keys: list[str]) -> list[str]:
    clean = sorted({key.strip() for key in role_keys if key.strip()})
    granted = set(zitadel.get_granted_role_keys())
    unknown = [key for key in clean if key not in granted]
    if unknown:
        raise InvalidError("Jawatan belum tersedia: " + ", ".join(sorted(unknown)))
    return clean


def validate_redirect_uris(uris: list[str]) -> list[str]:
    clean: list[str] = []
    for raw in uris:
        uri = raw.strip()
        if not uri:
            continue
        if len(uri) > 500 or "#" in uri:
            raise InvalidError("URI ubah hala tidak sah.")
        if not (
            uri.startswith("https://")
            or uri.startswith("http://localhost")
            or uri.startswith("http://127.0.0.1")
        ):
            raise InvalidError("URI ubah hala mesti HTTPS (kecuali localhost).")
        clean.append(uri)
    if not clean:
        raise InvalidError("Sekurang-kurangnya satu URI ubah hala diperlukan.")
    if len(clean) > 10:
        raise InvalidError("Maksimum 10 URI ubah hala.")
    return clean


def validate_delegation(
    zitadel: ZitadelClient,
    settings: Settings,
    assignable: list[str],
    delegator: list[str],
) -> tuple[list[str], list[str]]:
    """Check an app's delegated role config before it is saved.

    Validating here means a misconfigured app fails in the console, in front of
    the person who can fix it, instead of silently doing nothing during a
    warden appointment.
    """
    assignable_keys = validate_role_keys(zitadel, assignable)
    delegator_keys = validate_role_keys(zitadel, delegator)

    blocked = set(settings.admin_role_list) | {settings.zitadel_super_admin_role}
    forbidden = sorted(set(assignable_keys) & blocked)
    if forbidden:
        raise InvalidError(
            "Jawatan pentadbir tidak boleh diurus melalui aplikasi: "
            + ", ".join(forbidden)
        )

    overlap = sorted(set(assignable_keys) & set(delegator_keys))
    if overlap:
        raise InvalidError(
            "Jawatan pemberi kuasa tidak boleh menjadi jawatan yang diberikan: "
            + ", ".join(overlap)
        )

    if assignable_keys and not delegator_keys:
        raise InvalidError("Tetapkan jawatan yang boleh mengurus sebelum jawatan diberi.")

    if delegator_keys and not assignable_keys:
        raise InvalidError("Tetapkan jawatan yang boleh diberikan sebelum pengurus.")

    return assignable_keys, delegator_keys


def sync_apps(
    db: DbSession, zitadel: ZitadelClient, settings: Settings
) -> tuple[list[RegisteredApp], str | None]:
    try:
        remote = zitadel.list_apps()
    except ServiceError as exc:
        return all_apps(db), exc.message

    remote_ids = {item["zitadelAppId"] for item in remote if item.get("zitadelAppId")}
    for item in remote:
        zitadel_app_id = item.get("zitadelAppId") or ""
        client_id = item.get("clientId") or ""
        if not zitadel_app_id or not client_id:
            continue  # API/SAML apps are outside this console's scope

        app = db.scalar(
            select(RegisteredApp).where(RegisteredApp.zitadel_app_id == zitadel_app_id)
        )
        is_console = client_id == settings.zitadel_client_id
        if app is None:
            app = RegisteredApp(
                zitadel_app_id=zitadel_app_id,
                client_id=client_id,
                name=item.get("name") or "Aplikasi",
                slug=_unique_slug(db, item.get("name") or "Aplikasi"),
                description="Konsol pentadbir MITS IAM." if is_console else "",
                allowed_role_keys=(
                    [settings.zitadel_super_admin_role, settings.zitadel_school_admin_role]
                    if is_console
                    else []
                ),
                redirect_uris=list(item.get("redirectUris") or []),
                post_logout_redirect_uris=list(item.get("postLogoutRedirectUris") or []),
                status=item.get("status") or "active",
                is_console=is_console,
            )
            db.add(app)
            continue

        app.client_id = client_id
        app.name = item.get("name") or app.name
        app.redirect_uris = list(item.get("redirectUris") or [])
        app.post_logout_redirect_uris = list(item.get("postLogoutRedirectUris") or [])
        app.status = item.get("status") or app.status
        app.is_console = is_console or app.is_console
        if app.is_console and not app.allowed_role_keys:
            app.allowed_role_keys = [
                settings.zitadel_super_admin_role,
                settings.zitadel_school_admin_role,
            ]
        if app.is_console and not app.description:
            app.description = "Konsol pentadbir MITS IAM."
        if not app.slug:
            app.slug = _unique_slug(db, app.name, exclude=app.id)

    for app in all_apps(db):
        if app.zitadel_app_id not in remote_ids:
            app.status = "missing"

    db.commit()
    return all_apps(db), None


def create_app(
    db: DbSession,
    actor: User,
    payload: AppCreate,
    zitadel: ZitadelClient,
    settings: Settings,
) -> RegisteredApp:
    role_keys = validate_role_keys(zitadel, payload.allowedRoleKeys)
    assignable_keys, delegator_keys = validate_delegation(
        zitadel, settings, payload.assignableRoleKeys, payload.delegatorRoleKeys
    )
    redirects = validate_redirect_uris(payload.redirectUris)
    post_logout = (
        validate_redirect_uris(payload.postLogoutRedirectUris)
        if payload.postLogoutRedirectUris
        else []
    )

    created = zitadel.create_app(
        name=payload.name.strip(),
        redirect_uris=redirects,
        post_logout_uris=post_logout,
    )
    if not created.get("clientId"):
        raise UpstreamError("Aplikasi tidak dapat didaftarkan. Cuba lagi.")

    app = RegisteredApp(
        zitadel_app_id=created["zitadelAppId"],
        client_id=created["clientId"],
        name=payload.name.strip(),
        slug=_unique_slug(db, payload.name),
        description=payload.description.strip(),
        allowed_role_keys=role_keys,
        assignable_role_keys=assignable_keys,
        delegator_role_keys=delegator_keys,
        redirect_uris=redirects,
        post_logout_redirect_uris=post_logout,
        status="active",
        is_console=created["clientId"] == settings.zitadel_client_id,
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    audit_services.record(
        db,
        actor,
        action="app.create",
        target_type="app",
        target_id=str(app.id),
        target_name=app.name,
        meta={"clientId": app.client_id, "allowedRoleKeys": role_keys},
    )
    return app


def update_app(
    db: DbSession,
    actor: User,
    app: RegisteredApp,
    payload: AppUpdate,
    zitadel: ZitadelClient,
    settings: Settings,
) -> RegisteredApp:
    if payload.allowedRoleKeys is not None:
        app.allowed_role_keys = validate_role_keys(zitadel, payload.allowedRoleKeys)
    if payload.assignableRoleKeys is not None or payload.delegatorRoleKeys is not None:
        assignable = (
            payload.assignableRoleKeys
            if payload.assignableRoleKeys is not None
            else list(app.assignable_role_keys or [])
        )
        delegator = (
            payload.delegatorRoleKeys
            if payload.delegatorRoleKeys is not None
            else list(app.delegator_role_keys or [])
        )
        app.assignable_role_keys, app.delegator_role_keys = validate_delegation(
            zitadel, settings, assignable, delegator
        )
    if payload.description is not None:
        app.description = payload.description.strip()
    db.commit()
    db.refresh(app)
    audit_services.record(
        db,
        actor,
        action="app.update",
        target_type="app",
        target_id=str(app.id),
        target_name=app.name,
        meta={
            "allowedRoleKeys": list(app.allowed_role_keys or []),
            "assignableRoleKeys": list(app.assignable_role_keys or []),
            "delegatorRoleKeys": list(app.delegator_role_keys or []),
        },
    )
    return app


def setup(app: RegisteredApp, settings: Settings) -> AppSetup:
    callback = (app.redirect_uris or [""])[0]
    post_logout = (app.post_logout_redirect_uris or [""])[0]
    allowed = list(app.allowed_role_keys or [])
    assignable = list(app.assignable_role_keys or [])
    delegator = list(app.delegator_role_keys or [])
    env = "\n".join(
        [
            f"ZITADEL_ISSUER={settings.zitadel_issuer.rstrip('/')}",
            f"ZITADEL_CLIENT_ID={app.client_id}",
            f"ZITADEL_REDIRECT_URI={callback}",
            f"ZITADEL_POST_LOGOUT_URI={post_logout}",
            f"ALLOWED_ROLES={','.join(allowed)}",
            f"IAM_API_URL={settings.app_url.rstrip('/')}/api/delegated",
        ]
    )
    notes = [
        "Aplikasi menggunakan log masuk MITS Account.",
        "Jawatan dihantar dalam token log masuk. Aplikasi mesti menyemak jawatan yang dibenarkan.",
        "Jika jawatan tidak muncul, aktifkan 'Assert Roles on Authentication' untuk aplikasi ini.",
        "Perubahan jawatan digunakan pada log masuk seterusnya.",
    ]
    if app.is_console:
        notes.append("Aplikasi konsol; jangan dipadam.")
    if not allowed:
        notes.append("Tetapkan jawatan yang dibenarkan dahulu.")
    if assignable:
        notes.append(
            "Aplikasi ini boleh memberikan jawatan: "
            + ", ".join(assignable)
            + ". Hantar token pengguna dalam 'Authorization: Bearer'."
        )
        notes.append(
            "Hanya pemegang jawatan berikut boleh mengurus: " + ", ".join(delegator) + "."
        )
    return AppSetup(
        app=app_public(app),
        callbackUrl=callback,
        postLogoutUrl=post_logout,
        roleClaim=ROLE_CLAIM,
        allowedRoles=allowed,
        assignableRoles=assignable,
        delegatorRoles=delegator,
        env=env,
        notes=notes,
    )


def compute_access(apps: list[RegisteredApp], user_roles: list[str]) -> list[AppAccess]:
    role_set = set(user_roles)
    access: list[AppAccess] = []
    for app in apps:
        allowed = list(app.allowed_role_keys or [])
        matched = sorted(role_set & set(allowed))
        access.append(
            AppAccess(
                appId=str(app.id),
                appName=app.name,
                allowedRoleKeys=allowed,
                matchedRoleKeys=matched,
                hasAccess=bool(matched),
                isConsole=app.is_console,
            )
        )
    return access
