from __future__ import annotations
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.user import User

class UserRepository:

    def __init__(self, session: Session):
        self.session = session

    def get_by_email(self, email: str) -> User | None:
        return self.session.query(User).filter(
            User.email == email
        ).first()

    def get_by_id(self, user_id) -> User | None:
        return self.session.query(User).filter(
            User.user_id == user_id
        ).first()

    def list_users(self) -> list[User]:
        return self.session.query(User).filter(User.is_active == True).all()

    def create_user(self, user: User) -> User:
        existing = self.session.query(User).filter(
            User.email == user.email
        ).first()
        if existing:
            raise ValueError("Email already exists")

        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user

    def update_user_password(self, user_id, password_hash: str) -> User | None:
        user = self.session.query(User).filter(
            User.user_id == user_id
        ).first()
        if not user:
            return None

        user.password_hash = password_hash
        self.session.commit()
        self.session.refresh(user)
        return user