from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user, get_current_admin
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.user_repository import UserRepository
from app.services.feedback_service import FeedbackService
from app.schema.feedback import FeedbackCreateSchema, FeedbackResponse, PaginatedFeedbackResponse
from app.models.user import User

router = APIRouter(prefix="/feedback", tags=["feedback"])


def get_feedback_service(db: Session = Depends(get_db)) -> FeedbackService:
    return FeedbackService(FeedbackRepository(db), UserRepository(db))


@router.post("/", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def create_feedback(
    data: FeedbackCreateSchema,
    current_user: User = Depends(get_current_user),
    service: FeedbackService = Depends(get_feedback_service),
):
    fb = service.create_feedback(current_user.user_id, data)
    return FeedbackResponse.model_validate(fb)


# Admin listing endpoint is mounted under admin router; this file provides only the user create endpoint.
