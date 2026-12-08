from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DbSession

from ..database import get_db
from ..dependencies import Principal, require_super_admin
from ..schemas.audit import AuditListOut, AuditPublic
from ..services import audit_services
from ..utils import to_ms

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("", response_model=AuditListOut)
def list_audit(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=30, ge=1, le=100),
    _principal: Principal = Depends(require_super_admin),
    db: DbSession = Depends(get_db),
) -> AuditListOut:
    events, total = audit_services.list_events(db, offset=offset, limit=limit)
    return AuditListOut(
        events=[
            AuditPublic(
                id=str(event.id),
                actorName=event.actor_name,
                actorEmail=event.actor_email,
                action=event.action,
                targetType=event.target_type,
                targetId=event.target_id,
                targetName=event.target_name,
                meta=event.meta or {},
                createdAt=to_ms(event.created_at) or 0,
            )
            for event in events
        ],
        total=total,
        offset=offset,
        limit=limit,
    )
