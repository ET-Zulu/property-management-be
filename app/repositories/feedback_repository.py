from __future__ import annotations

from datetime import datetime
from typing import Optional, Tuple, List

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.feedback import Feedback
from app.models.user import User


class FeedbackRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, feedback: Feedback) -> Feedback:
        self.session.add(feedback)
        self.session.commit()
        self.session.refresh(feedback)
        return feedback

    def list_feedbacks(
        self,
        skip: int = 0,
        limit: int = 20,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        search_name: Optional[str] = None,
    ) -> Tuple[List[Feedback], int]:
        query = self.session.query(Feedback).join(User, Feedback.owner_id == User.user_id)

        if start_date is not None:
            query = query.filter(Feedback.created_at >= start_date)

        if end_date is not None:
            query = query.filter(Feedback.created_at <= end_date)

        if search_name:
            ilike_term = f"%{search_name}%"
            query = query.filter(func.lower(User.full_name).ilike(func.lower(ilike_term)))

        total = query.count()

        feedbacks = (
            query.order_by(Feedback.created_at.desc()).offset(skip).limit(limit).all()
        )

        return feedbacks, total
