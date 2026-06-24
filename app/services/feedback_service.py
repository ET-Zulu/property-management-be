from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.feedback import Feedback
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.user_repository import UserRepository
from app.schema.feedback import PaginatedFeedbackResponse, FeedbackResponse


class FeedbackService:
    def __init__(self, feedback_repo: FeedbackRepository, user_repo: UserRepository):
        self.feedback_repo = feedback_repo
        self.user_repo = user_repo

    def create_feedback(self, owner_id, data) -> Feedback:
        user = self.user_repo.get_by_id(owner_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )

        feedback = Feedback(owner_id=owner_id, title=data.title, description=data.description)
        return self.feedback_repo.create(feedback)

    def list_feedbacks(
        self,
        skip: int = 0,
        limit: int = 20,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        search_name: str | None = None,
    ) -> PaginatedFeedbackResponse:
        feedbacks, total = self.feedback_repo.list_feedbacks(
            skip=skip,
            limit=limit,
            start_date=start_date,
            end_date=end_date,
            search_name=search_name,
        )

        return PaginatedFeedbackResponse(
            total=total,
            skip=skip,
            limit=limit,
            data=[FeedbackResponse.model_validate(fb) for fb in feedbacks],
        )
