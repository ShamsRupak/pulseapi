import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, rate_limit_ip
from app.db.session import get_db
from app.models.incident import IncidentSeverity, IncidentStatus
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentResponse
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.incident import IncidentCreate, IncidentResponse, IncidentUpdate
from app.services.comment import add_comment_to_incident, list_comments_for_incident
from app.services.incident import (
    create_incident,
    delete_incident,
    get_incident,
    list_incidents,
    update_incident,
)

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("", response_model=PaginatedResponse[IncidentResponse], summary="List incidents")
async def list_incidents_endpoint(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_id: uuid.UUID | None = None,
    severity: IncidentSeverity | None = None,
    status: IncidentStatus | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await list_incidents(
        db, page=page, page_size=page_size, project_id=project_id, severity=severity, status=status
    )


@router.get("/{incident_id}", response_model=IncidentResponse, summary="Get incident by ID")
async def get_incident_endpoint(
    incident_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await get_incident(db, incident_id)


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=201,
    dependencies=[Depends(rate_limit_ip)],
    summary="Report a new incident",
)
async def create_incident_endpoint(
    data: IncidentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await create_incident(db, data, reporter_id=current_user.id)


@router.patch("/{incident_id}", response_model=IncidentResponse, summary="Update an incident")
async def update_incident_endpoint(
    incident_id: uuid.UUID,
    data: IncidentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await update_incident(db, incident_id, data, actor_id=current_user.id)


@router.delete(
    "/{incident_id}",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit_ip)],
    summary="Delete an incident (soft delete)",
)
async def delete_incident_endpoint(
    incident_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await delete_incident(db, incident_id, actor_id=current_user.id)
    return MessageResponse(message="Incident deleted successfully")


# --- Comments on incidents ---


@router.get(
    "/{incident_id}/comments",
    response_model=PaginatedResponse[CommentResponse],
    summary="List comments for an incident",
)
async def list_incident_comments(
    incident_id: uuid.UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await list_comments_for_incident(db, incident_id, page=page, page_size=page_size)


@router.post(
    "/{incident_id}/comments",
    response_model=CommentResponse,
    status_code=201,
    dependencies=[Depends(rate_limit_ip)],
    summary="Add a comment to an incident",
)
async def create_incident_comment(
    incident_id: uuid.UUID,
    data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await add_comment_to_incident(db, incident_id, data, author_id=current_user.id)
