import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CommentCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=5000)


class CommentResponse(BaseModel):
    id: uuid.UUID
    body: str
    author_id: uuid.UUID
    task_id: uuid.UUID | None
    incident_id: uuid.UUID | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
