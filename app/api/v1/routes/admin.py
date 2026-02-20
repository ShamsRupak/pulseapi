import math
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import require_admin
from app.db.session import get_db
from app.models.audit_log import AuditAction, AuditLog
from app.models.user import User
from app.repositories.audit_log import AuditLogRepository
from app.repositories.user import UserRepository
from app.schemas.audit_log import AuditLogResponse
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.user import UserAdminResponse
from app.services.audit import record_audit

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/users",
    response_model=PaginatedResponse[UserAdminResponse],
    summary="List all users (admin only)",
)
async def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = UserRepository(db)
    items, total = await repo.get_all(offset=(page - 1) * page_size, limit=page_size)
    return PaginatedResponse[UserAdminResponse](
        items=[UserAdminResponse.model_validate(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


@router.post(
    "/users/{user_id}/deactivate",
    response_model=MessageResponse,
    summary="Deactivate a user (admin only)",
)
async def deactivate_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("User", str(user_id))
    user.is_active = False
    user.deleted_at = datetime.now(UTC)
    await db.flush()
    await record_audit(db, AuditAction.UPDATE, "user", user_id, admin.id, "User deactivated")
    return MessageResponse(message="User deactivated successfully")


@router.get(
    "/audit-logs",
    response_model=PaginatedResponse[AuditLogResponse],
    summary="View audit logs (admin only)",
)
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    entity_type: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = AuditLogRepository(db)
    filters = []
    if entity_type:
        filters.append(AuditLog.entity_type == entity_type)
    items, total = await repo.get_all(
        offset=(page - 1) * page_size, limit=page_size, filters=filters
    )
    return PaginatedResponse[AuditLogResponse](
        items=[AuditLogResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )
