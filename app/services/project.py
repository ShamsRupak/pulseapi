import math
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.redis import cache_delete_pattern, cache_get, cache_set
from app.models.audit_log import AuditAction
from app.models.project import Project
from app.repositories.project import ProjectRepository
from app.schemas.common import PaginatedResponse
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.audit import record_audit

CACHE_PREFIX = "projects"


async def list_projects(
    db: AsyncSession, page: int = 1, page_size: int = 20, search: str | None = None
) -> PaginatedResponse[ProjectResponse]:
    cache_key = f"{CACHE_PREFIX}:list:{page}:{page_size}:{search or ''}"
    cached = await cache_get(cache_key)
    if cached:
        return PaginatedResponse[ProjectResponse](**cached)

    repo = ProjectRepository(db)
    filters = []
    if search:
        filters.append(Project.name.ilike(f"%{search}%"))

    items, total = await repo.get_all(
        offset=(page - 1) * page_size, limit=page_size, filters=filters
    )
    response = PaginatedResponse[ProjectResponse](
        items=[ProjectResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )
    await cache_set(cache_key, response.model_dump(mode="json"), ttl_seconds=30)
    return response


async def get_project(db: AsyncSession, project_id: uuid.UUID) -> ProjectResponse:
    repo = ProjectRepository(db)
    project = await repo.get_by_id(project_id)
    if not project:
        raise NotFoundError("Project", str(project_id))
    return ProjectResponse.model_validate(project)


async def create_project(
    db: AsyncSession, data: ProjectCreate, owner_id: uuid.UUID
) -> ProjectResponse:
    repo = ProjectRepository(db)
    existing = await repo.get_by_slug(data.slug)
    if existing:
        raise ConflictError(detail=f"Project with slug '{data.slug}' already exists")

    project = await repo.create(
        name=data.name,
        description=data.description,
        slug=data.slug,
        owner_id=owner_id,
    )
    await record_audit(db, AuditAction.CREATE, "project", project.id, owner_id)
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
    return ProjectResponse.model_validate(project)


async def update_project(
    db: AsyncSession, project_id: uuid.UUID, data: ProjectUpdate, actor_id: uuid.UUID
) -> ProjectResponse:
    repo = ProjectRepository(db)
    update_data = data.model_dump(exclude_unset=True)
    project = await repo.update(project_id, **update_data)
    if not project:
        raise NotFoundError("Project", str(project_id))
    await record_audit(db, AuditAction.UPDATE, "project", project.id, actor_id)
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
    return ProjectResponse.model_validate(project)


async def delete_project(db: AsyncSession, project_id: uuid.UUID, actor_id: uuid.UUID) -> None:
    repo = ProjectRepository(db)
    deleted = await repo.soft_delete(project_id)
    if not deleted:
        raise NotFoundError("Project", str(project_id))
    await record_audit(db, AuditAction.DELETE, "project", project_id, actor_id)
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
