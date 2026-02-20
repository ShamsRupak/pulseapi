import math
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.core.redis import cache_delete_pattern, cache_get, cache_set
from app.models.audit_log import AuditAction
from app.models.task import Task, TaskStatus
from app.repositories.project import ProjectRepository
from app.repositories.task import TaskRepository
from app.repositories.user import UserRepository
from app.schemas.common import PaginatedResponse
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.services.audit import record_audit

CACHE_PREFIX = "tasks"


async def list_tasks(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    project_id: uuid.UUID | None = None,
    status: TaskStatus | None = None,
    assignee_id: uuid.UUID | None = None,
) -> PaginatedResponse[TaskResponse]:
    cache_key = f"{CACHE_PREFIX}:list:{page}:{page_size}:{project_id}:{status}:{assignee_id}"
    cached = await cache_get(cache_key)
    if cached:
        return PaginatedResponse[TaskResponse](**cached)

    repo = TaskRepository(db)
    filters = []
    if project_id:
        filters.append(Task.project_id == project_id)
    if status:
        filters.append(Task.status == status)
    if assignee_id:
        filters.append(Task.assignee_id == assignee_id)

    items, total = await repo.get_all(
        offset=(page - 1) * page_size, limit=page_size, filters=filters
    )
    response = PaginatedResponse[TaskResponse](
        items=[TaskResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )
    await cache_set(cache_key, response.model_dump(mode="json"), ttl_seconds=30)
    return response


async def get_task(db: AsyncSession, task_id: uuid.UUID) -> TaskResponse:
    repo = TaskRepository(db)
    task = await repo.get_by_id(task_id)
    if not task:
        raise NotFoundError("Task", str(task_id))
    return TaskResponse.model_validate(task)


async def create_task(db: AsyncSession, data: TaskCreate, actor_id: uuid.UUID) -> TaskResponse:
    # Verify project exists
    project_repo = ProjectRepository(db)
    project = await project_repo.get_by_id(data.project_id)
    if not project:
        raise NotFoundError("Project", str(data.project_id))

    # Verify assignee exists if provided
    if data.assignee_id:
        user_repo = UserRepository(db)
        assignee = await user_repo.get_by_id(data.assignee_id)
        if not assignee:
            raise BadRequestError(detail="Assignee user not found")

    repo = TaskRepository(db)
    task = await repo.create(
        title=data.title,
        description=data.description,
        priority=data.priority,
        project_id=data.project_id,
        assignee_id=data.assignee_id,
    )
    await record_audit(db, AuditAction.CREATE, "task", task.id, actor_id)
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
    return TaskResponse.model_validate(task)


async def update_task(
    db: AsyncSession, task_id: uuid.UUID, data: TaskUpdate, actor_id: uuid.UUID
) -> TaskResponse:
    if data.assignee_id:
        user_repo = UserRepository(db)
        assignee = await user_repo.get_by_id(data.assignee_id)
        if not assignee:
            raise BadRequestError(detail="Assignee user not found")

    repo = TaskRepository(db)
    update_data = data.model_dump(exclude_unset=True)
    task = await repo.update(task_id, **update_data)
    if not task:
        raise NotFoundError("Task", str(task_id))

    details = None
    if data.assignee_id:
        details = f"Assigned to {data.assignee_id}"
    if data.status:
        details = f"Status changed to {data.status.value}"

    await record_audit(db, AuditAction.UPDATE, "task", task.id, actor_id, details)
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
    return TaskResponse.model_validate(task)


async def delete_task(db: AsyncSession, task_id: uuid.UUID, actor_id: uuid.UUID) -> None:
    repo = TaskRepository(db)
    deleted = await repo.soft_delete(task_id)
    if not deleted:
        raise NotFoundError("Task", str(task_id))
    await record_audit(db, AuditAction.DELETE, "task", task_id, actor_id)
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
