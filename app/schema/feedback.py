from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, field_validator

from app.schema.user import UserResponse


class FeedbackCreateSchema(BaseModel):
    title: str
    description: str

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str):
        if not value or not value.strip():
            raise ValueError("Title cannot be empty")
        return value.strip()

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str):
        if not value or not value.strip():
            raise ValueError("Description cannot be empty")
        return value.strip()


class FeedbackResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str
    owner: UserResponse
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PaginatedFeedbackResponse(BaseModel):
    total: int
    skip: int
    limit: int
    data: List[FeedbackResponse]

    model_config = {"from_attributes": True}
