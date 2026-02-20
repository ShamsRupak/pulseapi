import math
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.redis import cache_delete_pattern, cache_get, cache_set
from app.models.audit_log import AuditAction
from app.models.incident import Incident, IncidentSeverity, IncidentStatus
from app.repositories.incident import IncidentRepository
from app.repositories.project import ProjectRepository
from app.schemas.common import PaginatedResponse
from app.schemas.incident import IncidentCreate, IncidentResponse, IncidentUpdate
from app.services.audit import record_audit

CACHE_PREFIX = "incidents"


async def list_incidents(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    project_id: uuid.UUID | None = None,
    severity: IncidentSeverity | None = None,
    status: IncidentStatus | None = None,
) -> PaginatedResponse[IncidentResponse]:
    cache_key = f"{CACHE_PREFIX}:list:{page}:{page_size}:{project_id}:{severity}:{status}"
    cached = await cache_get(cache_key)
    if cached:
        return PaginatedResponse[IncidentResponse](**cached)

    repo = IncidentRepository(db)
    filters = []
    if project_id:
        filters.append(Incident.project_id == project_id)
    if severity:
        filters.append(Incident.severity == severity)
    if status:
        filters.append(Incident.status == status)

    items, total = await repo.get_all(
        offset=(page - 1) * page_size, limit=page_size, filters=filters
    )
    response = PaginatedResponse[IncidentResponse](
        items=[IncidentResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )
    await cache_set(cache_key, response.model_dump(mode="json"), ttl_seconds=30)
    return response


async def get_incident(db: AsyncSession, incident_id: uuid.UUID) -> IncidentResponse:
    repo = IncidentRepository(db)
    incident = await repo.get_by_id(incident_id)
    if not incident:
        raise NotFoundError("Incident", str(incident_id))
    return IncidentResponse.model_validate(incident)


async def create_incident(
    db: AsyncSession, data: IncidentCreate, reporter_id: uuid.UUID
) -> IncidentResponse:
    project_repo = ProjectRepository(db)
    project = await project_repo.get_by_id(data.project_id)
    if not project:
        raise NotFoundError("Project", str(data.project_id))

    repo = IncidentRepository(db)
    incident = await repo.create(
        title=data.title,
        description=data.description,
        severity=data.severity,
        project_id=data.project_id,
        reported_by_id=reporter_id,
        timeline_notes=data.timeline_notes,
    )
    await record_audit(
        db,
        AuditAction.CREATE,
        "incident",
        incident.id,
        reporter_id,
        f"Severity: {data.severity.value}",
    )
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
    return IncidentResponse.model_validate(incident)


async def update_incident(
    db: AsyncSession, incident_id: uuid.UUID, data: IncidentUpdate, actor_id: uuid.UUID
) -> IncidentResponse:
    repo = IncidentRepository(db)
    update_data = data.model_dump(exclude_unset=True)
    incident = await repo.update(incident_id, **update_data)
    if not incident:
        raise NotFoundError("Incident", str(incident_id))

    details_parts = []
    if data.status:
        details_parts.append(f"Status -> {data.status.value}")
    if data.severity:
        details_parts.append(f"Severity -> {data.severity.value}")
    details = "; ".join(details_parts) if details_parts else None

    await record_audit(db, AuditAction.UPDATE, "incident", incident.id, actor_id, details)
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
    return IncidentResponse.model_validate(incident)


async def delete_incident(db: AsyncSession, incident_id: uuid.UUID, actor_id: uuid.UUID) -> None:
    repo = IncidentRepository(db)
    deleted = await repo.soft_delete(incident_id)
    if not deleted:
        raise NotFoundError("Incident", str(incident_id))
    await record_audit(db, AuditAction.DELETE, "incident", incident_id, actor_id)
    await cache_delete_pattern(f"{CACHE_PREFIX}:*")
