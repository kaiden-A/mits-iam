from pydantic import BaseModel


class AuditPublic(BaseModel):
    id: str
    actorName: str
    actorEmail: str
    action: str
    targetType: str
    targetId: str
    targetName: str
    meta: dict
    createdAt: int


class AuditListOut(BaseModel):
    events: list[AuditPublic]
    total: int
    offset: int
    limit: int
