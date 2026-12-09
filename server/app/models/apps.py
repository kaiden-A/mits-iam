import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base
from .common import utcnow


class RegisteredApp(Base):
    __tablename__ = "registered_apps"
    __table_args__ = (
        Index("ix_mits_iam_apps_zitadel_app_id", "zitadel_app_id", unique=True),
        Index("ix_mits_iam_apps_client_id", "client_id", unique=True),
        Index("ix_mits_iam_apps_slug", "slug", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    zitadel_app_id: Mapped[str] = mapped_column(String(64), nullable=False)
    client_id: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(400), default="", nullable=False)
    allowed_role_keys: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    # Roles this app may grant through /api/delegated. Empty means the app is
    # not allowed to manage roles at all.
    assignable_role_keys: Mapped[list[str]] = mapped_column(
        JSONB, default=list, nullable=False
    )
    # Roles whose holders may perform that delegation from inside the app.
    delegator_role_keys: Mapped[list[str]] = mapped_column(
        JSONB, default=list, nullable=False
    )
    redirect_uris: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    post_logout_redirect_uris: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    is_console: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
