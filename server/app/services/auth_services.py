from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DbSession

from ..config import Settings
from ..models import Session as SessionRow
from ..models import User
from ..schemas.auth import MeOut
from ..utils import to_ms
from . import security
from .errors import ConflictError, UnauthorizedError
from .zitadel import ZitadelClient

LAST_USED_THROTTLE = timedelta(minutes=5)


def _now() -> datetime:
    return datetime.now(UTC)


def _email_verified(claims: dict[str, Any]) -> bool:
    value = claims.get("email_verified")
    return value is True or value == 1 or (isinstance(value, str) and value.lower() == "true")


def _identity_from_claims(claims: dict[str, Any]) -> tuple[str, str, str]:
    subject = claims.get("sub")
    if not subject:
        raise UnauthorizedError("Penyedia identiti tidak memulangkan subjek.")
    email = str(claims.get("email") or "").strip().lower()
    if not email:
        raise UnauthorizedError("Penyedia identiti tidak memulangkan alamat e-mel.")
    if len(email) > 320:
        raise UnauthorizedError("Alamat e-mel terlalu panjang.")
    if not _email_verified(claims):
        raise UnauthorizedError("Alamat e-mel belum disahkan.")
    name = str(claims.get("name") or claims.get("preferred_username") or email.split("@")[0]).strip()
    return str(subject)[:200], email, (name or "Pengguna")[:200]


def roles_from_claims(claims: dict[str, Any]) -> list[str]:
    return ZitadelClient.roles_from_claims(claims)


def has_admin_role(roles: list[str], settings: Settings) -> bool:
    return bool(set(roles) & set(settings.admin_role_list))


def has_super_admin(roles: list[str], settings: Settings) -> bool:
    return settings.zitadel_super_admin_role in roles


def upsert_user_from_claims(
    db: DbSession, claims: dict[str, Any], roles: list[str]
) -> User:
    """Just-in-time provisioning from verified IdP claims."""
    subject, email, name = _identity_from_claims(claims)
    now = _now()

    user = db.scalar(select(User).where(User.zitadel_sub == subject))
    if user is not None:
        if user.email != email:
            owner = db.scalar(
                select(User).where(func.lower(User.email) == email, User.id != user.id)
            )
            if owner is not None:
                raise ConflictError("E-mel itu sudah dikaitkan dengan akaun lain.")
            user.email = email
        if name and user.name != name:
            user.name = name
        user.roles = sorted(set(roles))
        user.last_login_at = now
        db.commit()
        return user

    existing = db.scalar(select(User).where(func.lower(User.email) == email))
    if existing is not None:
        if existing.zitadel_sub is not None:
            raise ConflictError("E-mel itu sudah dikaitkan dengan akaun lain.")
        existing.zitadel_sub = subject
        existing.name = name
        existing.roles = sorted(set(roles))
        existing.last_login_at = now
        db.commit()
        return existing

    user = User(
        zitadel_sub=subject,
        email=email,
        name=name,
        roles=sorted(set(roles)),
        last_login_at=now,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raced = db.scalar(select(User).where(User.zitadel_sub == subject))
        if raced is not None:
            return raced
        raise ConflictError("E-mel itu sudah dikaitkan dengan akaun lain.") from exc
    return user


def create_session(
    db: DbSession,
    user: User,
    *,
    settings: Settings,
    user_agent: str | None = None,
    ip: str | None = None,
) -> str:
    token = security.new_session_token()
    now = _now()
    expires = now + timedelta(hours=settings.session_ttl_hours)
    db.add(
        SessionRow(
            user_id=user.id,
            token_hash=security.hash_token(token),
            kind="web",
            expires_at=expires,
            created_at=now,
            last_used_at=now,
            ip=(ip or "")[:64] or None,
            user_agent=(user_agent or "")[:500] or None,
        )
    )
    user.last_login_at = now
    db.commit()
    return token


def session_user(db: DbSession, token: str | None, *, settings: Settings) -> User | None:
    if not token:
        return None
    now = _now()
    row = db.scalar(select(SessionRow).where(SessionRow.token_hash == security.hash_token(token)))
    if row is None:
        return None
    if row.expires_at <= now:
        db.delete(row)
        db.commit()
        return None
    user = db.get(User, row.user_id)
    if user is None:
        db.delete(row)
        db.commit()
        return None

    if row.last_used_at is None or now - row.last_used_at > LAST_USED_THROTTLE:
        row.last_used_at = now
        db.commit()
    return user


def revoke_session(db: DbSession, token: str | None) -> None:
    if not token:
        return
    row = db.scalar(select(SessionRow).where(SessionRow.token_hash == security.hash_token(token)))
    if row is not None:
        db.delete(row)
        db.commit()


def me_out(user: User, roles: list[str], settings: Settings) -> MeOut:
    return MeOut(
        id=str(user.id),
        name=user.name or "Pengguna",
        email=user.email,
        roles=roles,
        isAdmin=has_admin_role(roles, settings),
        isSuperAdmin=has_super_admin(roles, settings),
        lastLoginAt=to_ms(user.last_login_at),
    )
