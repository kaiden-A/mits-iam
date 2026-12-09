from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

SERVER_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
ENV_FILE = SERVER_ENV_FILE if SERVER_ENV_FILE.exists() else ROOT_ENV_FILE


def _normalize_database_url(url: str) -> str:
    """Normalize Postgres for SQLAlchemy + pg8000.

    pg8000 is pure Python; libpq-only query parameters (sslmode,
    channel_binding, cert paths) are dropped. SSL is configured in database.py
    and alembic/env.py with an explicit ssl_context.
    """
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+pg8000://", 1)
    head, sep, query = url.partition("?")
    if not sep:
        return url
    dropped = ("channel_binding=", "sslmode=", "sslrootcert=", "sslcert=", "sslkey=")
    kept = [part for part in query.split("&") if part and not part.startswith(dropped)]
    return f"{head}?{'&'.join(kept)}" if kept else head


def _ssl_required(url: str) -> bool:
    return any(
        part.startswith("sslmode=") and part.split("=", 1)[1] in {"require", "verify-ca", "verify-full"}
        for part in url.partition("?")[2].split("&")
    )


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    database_url: str
    database_url_direct: str = ""
    db_schema: str = "mits_iam"

    environment: str = "development"
    log_level: str = "INFO"

    app_secret: str = "dev-only-insecure-secret"
    app_url: str = "http://localhost:3000"
    web_origin: str = "http://localhost:3000"

    session_cookie_name: str = "iam_session"
    session_ttl_hours: int = 12
    cookie_secure: bool = False

    zitadel_issuer: str = "https://<instance>.zitadel.cloud"
    zitadel_client_id: str = ""
    zitadel_org_id: str = ""
    zitadel_project_id: str = ""
    zitadel_owner_org_id: str = ""
    zitadel_redirect_uri: str = "http://localhost:3000/api/auth/callback"
    zitadel_post_logout_uri: str = "http://localhost:3000/login"
    zitadel_bot_token: str = ""
    zitadel_ui_locale: str = "en"

    zitadel_admin_roles: str = "super_admin,admin_sekolah"
    zitadel_super_admin_role: str = "super_admin"
    zitadel_school_admin_role: str = "admin_sekolah"

    # Staff roles that may receive a delegated role. Empty means every human
    # user is eligible, which is rarely what you want.
    teacher_roles: str = "guru_biasa,guru_displin"
    zitadel_project_admin: bool = True
    zitadel_grant_write: bool = False

    app_timezone: str = "Asia/Kuala_Lumpur"
    cors_origins: str = ""

    @property
    def sqlalchemy_url(self) -> str:
        return _normalize_database_url(self.database_url)

    @property
    def alembic_database_url(self) -> str:
        return _normalize_database_url(self.database_url_direct or self.database_url)

    @property
    def ssl_required(self) -> bool:
        return _ssl_required(self.database_url)

    @property
    def alembic_ssl_required(self) -> bool:
        return _ssl_required(self.database_url_direct or self.database_url)

    @property
    def admin_role_list(self) -> list[str]:
        return [role.strip() for role in self.zitadel_admin_roles.split(",") if role.strip()]

    @property
    def teacher_role_list(self) -> list[str]:
        return [role.strip() for role in self.teacher_roles.split(",") if role.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]
