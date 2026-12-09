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
    actor_name: str | None = None,
    actor_email: str | None = None,
) -> None:
    """Append an audit event.

    ``actor_name``/``actor_email`` override the local row for callers that have
    no console account, such as a signed-in user acting through a delegated
    application. IAM never provisions a local account for them.
    """
    db.add(
        AuditEvent(
            actor_user_id=actor.id if actor else None,
            actor_name=(actor_name or (actor.name if actor else "Sistem"))[:200],
            actor_email=(actor_email if actor_email is not None else (actor.email if actor else ""))[:320],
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
