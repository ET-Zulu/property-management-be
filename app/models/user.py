import uuid
from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field
from sqlalchemy import Column, String
from enum import Enum


class UserRole(str, Enum):
    OWNER = "OWNER"
    BROKER = "BROKER"
    ADMIN = "ADMIN"


class User(SQLModel, table=True):
    __tablename__ = "users"

    user_id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        index=True
    )

    full_name: str = Field(
        sa_column=Column(String(200), nullable=False)
    )

    email: str = Field(
        sa_column=Column(String(320), unique=True, nullable=False)
    )

    phone_number: Optional[str] = Field(
        default=None,
        sa_column=Column(String(30))
    )

    password_hash: str = Field(
        sa_column=Column(String(256), nullable=False)
    )

    role: UserRole

    is_active: bool = Field(default=True)

    created_at: datetime = Field(default_factory=datetime.utcnow)