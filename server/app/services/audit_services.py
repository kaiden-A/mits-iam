from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from ..models import AuditEvent, User


def record(
    db: DbSession,
    actor: User | None,
    *,
    action: str,
    target_type: str,
    target_id: str = "",
    target_name: str = "",
    meta: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_user_id=actor.id if actor else None,
            actor_name=actor.name if actor else "Sistem",
            actor_email=actor.email if actor else "",
            action=action,
            target_type=target_type,
            target_id=(target_id or "")[:128],
            target_name=(target_name or "")[:200],
            meta=meta or {},
        )
    )
    db.commit()


def list_events(db: DbSession, *, offset: int, limit: int) -> tuple[list[AuditEvent], int]:
    total = int(db.scalar(select(func.count()).select_from(AuditEvent)) or 0)
    rows = db.scalars(
        select(AuditEvent)
        .order_by(AuditEvent.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return list(rows), total
