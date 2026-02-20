import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditAction
from app.repositories.audit_log import AuditLogRepository


async def record_audit(
    db: AsyncSession,
    action: AuditAction,
    entity_type: str,
    entity_id: uuid.UUID,
    actor_id: uuid.UUID,
    details: str | None = None,
) -> None:
    """Record an audit log entry."""
    repo = AuditLogRepository(db)
    await repo.create(
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        actor_id=actor_id,
        details=details,
    )
