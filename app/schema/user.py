from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, field_validator

from app.models.user import UserRole


class UserResponse(BaseModel):
    """User data returned in admin responses."""

    user_id: uuid.UUID
    full_name: str
    email: EmailStr
    phone_number: Optional[str] = None
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class UserUpdateSchema(BaseModel):
    """Partial update fields for admin user management."""

    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    role: Optional[UserRole] = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value):
        if value is not None and not value.strip():
            raise ValueError("Full name cannot be empty")
        return value.strip() if value is not None else value

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value):
        if value is not None and not value.strip():
            raise ValueError("Phone number cannot be empty")
        return value.strip() if value is not None else value


class ProfileUpdateSchema(BaseModel):
    """Fields that a user can update on their own profile."""

    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    role: Optional[UserRole] = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value):
        if value is not None and not value.strip():
            raise ValueError("Full name cannot be empty")
        return value.strip() if value is not None else value

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value):
        if value is not None and not value.strip():
            raise ValueError("Phone number cannot be empty")
        return value.strip() if value is not None else value

    @field_validator("role")
    @classmethod
    def validate_role(cls, value):
        if value == UserRole.ADMIN:
            raise ValueError("Cannot update role to ADMIN")
        return value


class PaginatedUserResponse(BaseModel):
    """Paginated admin user list response."""

    total: int
    skip: int
    limit: int
    data: List[UserResponse]

    model_config = {"from_attributes": True}


class ListingsSummaryResponse(BaseModel):
    total_users_with_listings: int
    total_amount_collected: int


class UserListingStatsResponse(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: EmailStr
    listing_count: int
    total_amount: int

    model_config = {"from_attributes": True}


class PaginatedUserListingStatsResponse(BaseModel):
    total: int
    skip: int
    limit: int
    data: List[UserListingStatsResponse]

    model_config = {"from_attributes": True}
