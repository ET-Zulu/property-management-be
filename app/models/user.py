import uuid

from sqlalchemy import Column, String, Boolean, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from enum import Enum as PyEnum

from app.db.base import Base, TimestampMixin


class UserRole(PyEnum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    full_name = Column(String(200), nullable=False)

    email = Column(String(320), unique=True, nullable=False, index=True)

    phone_number = Column(String(30), nullable=True)

    password_hash = Column(String(256), nullable=False)

    role = Column(SQLEnum(UserRole, name="user_role"), nullable=False)

    is_active = Column(Boolean, default=True)

    # RELATIONSHIPS
    properties = relationship(
        "Property", back_populates="owner", cascade="all, delete-orphan"
    )

    payments = relationship(
        "Payment", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
