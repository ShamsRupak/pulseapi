import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, rate_limit_ip
from app.db.session import get_db
from app.models.task import TaskStatus
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentResponse
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.services.comment import add_comment_to_task, list_comments_for_task
from app.services.task import create_task, delete_task, get_task, list_tasks, update_task

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("", response_model=PaginatedResponse[TaskResponse], summary="List tasks")
async def list_tasks_endpoint(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_id: uuid.UUID | None = None,
    status: TaskStatus | None = None,
    assignee_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await list_tasks(
        db,
        page=page,
        page_size=page_size,
        project_id=project_id,
        status=status,
        assignee_id=assignee_id,
    )


@router.get("/{task_id}", response_model=TaskResponse, summary="Get task by ID")
async def get_task_endpoint(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await get_task(db, task_id)


@router.post(
    "",
    response_model=TaskResponse,
    status_code=201,
    dependencies=[Depends(rate_limit_ip)],
    summary="Create a new task",
)
async def create_task_endpoint(
    data: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await create_task(db, data, actor_id=current_user.id)


@router.patch("/{task_id}", response_model=TaskResponse, summary="Update a task")
async def update_task_endpoint(
    task_id: uuid.UUID,
    data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await update_task(db, task_id, data, actor_id=current_user.id)


@router.delete(
    "/{task_id}",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit_ip)],
    summary="Delete a task (soft delete)",
)
async def delete_task_endpoint(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await delete_task(db, task_id, actor_id=current_user.id)
    return MessageResponse(message="Task deleted successfully")


# --- Comments on tasks ---


@router.get(
    "/{task_id}/comments",
    response_model=PaginatedResponse[CommentResponse],
    summary="List comments for a task",
)
async def list_task_comments(
    task_id: uuid.UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await list_comments_for_task(db, task_id, page=page, page_size=page_size)


@router.post(
    "/{task_id}/comments",
    response_model=CommentResponse,
    status_code=201,
    dependencies=[Depends(rate_limit_ip)],
    summary="Add a comment to a task",
)
async def create_task_comment(
    task_id: uuid.UUID,
    data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await add_comment_to_task(db, task_id, data, author_id=current_user.id)
