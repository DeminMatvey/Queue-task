import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.request import RequestStatus


class RequestCreate(BaseModel):
    text: str = Field(min_length=1, max_length=10_000)


class RequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: RequestStatus
    text: str
    category: str | None
    error_reason: str | None
    created_at: datetime
    updated_at: datetime


class RequestList(BaseModel):
    items: list[RequestOut]
    total: int
    limit: int
    offset: int