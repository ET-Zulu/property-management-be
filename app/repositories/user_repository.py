from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_email(self, email: str) -> User | None:
        return self.session.query(User).filter(User.email == email).first()

    def get_by_id(self, user_id) -> User | None:
        return self.session.query(User).filter(User.user_id == user_id).first()

    def list_users(
        self,
        active: bool | None = True,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[User], int]:
        query = self.session.query(User)

        if active is not None:
            query = query.filter(User.is_active == active)

        total = query.count()
        users = (
            query.order_by(User.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return users, total

    def create_user(self, user: User) -> User:
        existing = self.session.query(User).filter(User.email == user.email).first()
        if existing:
            raise ValueError("Email already exists")

        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user

    def update_user_password(self, user_id, password_hash: str) -> User | None:
        user = self.session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return None

        user.password_hash = password_hash
        self.session.commit()
        self.session.refresh(user)
        return user

    def update_user(self, existing_user: User, data: dict) -> User:
        for field, value in data.items():
            if hasattr(existing_user, field):
                setattr(existing_user, field, value)

        self.session.commit()
        self.session.refresh(existing_user)
        return existing_user

    def soft_delete(self, existing_user: User) -> None:
        existing_user.is_active = False
        self.session.commit()
