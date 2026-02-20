import math
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.audit_log import AuditAction
from app.models.comment import Comment
from app.repositories.comment import CommentRepository
from app.repositories.incident import IncidentRepository
from app.repositories.task import TaskRepository
from app.schemas.comment import CommentCreate, CommentResponse
from app.schemas.common import PaginatedResponse
from app.services.audit import record_audit


async def add_comment_to_task(
    db: AsyncSession, task_id: uuid.UUID, data: CommentCreate, author_id: uuid.UUID
) -> CommentResponse:
    task_repo = TaskRepository(db)
    task = await task_repo.get_by_id(task_id)
    if not task:
        raise NotFoundError("Task", str(task_id))

    repo = CommentRepository(db)
    comment = await repo.create(body=data.body, author_id=author_id, task_id=task_id)
    await record_audit(
        db, AuditAction.CREATE, "comment", comment.id, author_id, f"On task {task_id}"
    )
    return CommentResponse.model_validate(comment)


async def add_comment_to_incident(
    db: AsyncSession, incident_id: uuid.UUID, data: CommentCreate, author_id: uuid.UUID
) -> CommentResponse:
    incident_repo = IncidentRepository(db)
    incident = await incident_repo.get_by_id(incident_id)
    if not incident:
        raise NotFoundError("Incident", str(incident_id))

    repo = CommentRepository(db)
    comment = await repo.create(body=data.body, author_id=author_id, incident_id=incident_id)
    await record_audit(
        db, AuditAction.CREATE, "comment", comment.id, author_id, f"On incident {incident_id}"
    )
    return CommentResponse.model_validate(comment)


async def list_comments_for_task(
    db: AsyncSession, task_id: uuid.UUID, page: int = 1, page_size: int = 20
) -> PaginatedResponse[CommentResponse]:
    repo = CommentRepository(db)
    filters = [Comment.task_id == task_id]
    items, total = await repo.get_all(
        offset=(page - 1) * page_size, limit=page_size, filters=filters
    )
    return PaginatedResponse[CommentResponse](
        items=[CommentResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


async def list_comments_for_incident(
    db: AsyncSession, incident_id: uuid.UUID, page: int = 1, page_size: int = 20
) -> PaginatedResponse[CommentResponse]:
    repo = CommentRepository(db)
    filters = [Comment.incident_id == incident_id]
    items, total = await repo.get_all(
        offset=(page - 1) * page_size, limit=page_size, filters=filters
    )
    return PaginatedResponse[CommentResponse](
        items=[CommentResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )
