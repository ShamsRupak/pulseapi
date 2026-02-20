import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.audit_log import AuditAction


class AuditLogResponse(BaseModel):
    id: uuid.UUID
    action: AuditAction
    entity_type: str
    entity_id: str
    actor_id: uuid.UUID
    details: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
