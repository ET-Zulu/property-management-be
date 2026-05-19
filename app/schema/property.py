from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, field_validator

from app.models.property import ListingType, PropertyCategory

# ─────────────────────────────────────────
# REQUEST SCHEMAS (what the lessor sends)
# ─────────────────────────────────────────


class PropertyCreateSchema(BaseModel):
    """
    Used for POST /api/properties/
    Images are handled separately as UploadFile in the endpoint
    because FastAPI handles files outside of Pydantic schemas.
    """

    title: str
    description: Optional[str] = None
    category: PropertyCategory
    listing_type: ListingType
    price: Decimal
    address: str
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, value):
        if not value.strip():
            raise ValueError("Title cannot be empty")
        return value.strip()

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, value):
        if value <= 0:
            raise ValueError("Price must be greater than zero")
        return value


class PropertyUpdateSchema(BaseModel):
    """
    Used for PATCH /api/properties/{id}
    All fields are optional — only send what changed.
    """

    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[PropertyCategory] = None
    listing_type: Optional[ListingType] = None
    price: Optional[Decimal] = None
    address: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, value):
        if value is not None and value <= 0:
            raise ValueError("Price must be greater than zero")
        return value

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, value):
        if value is not None and not value.strip():
            raise ValueError("Title cannot be empty")
        return value.strip() if value else value


class PropertyReplaceSchema(BaseModel):
    """
    Used for PUT /api/properties/{id}
    All required fields must be sent — full replacement.
    """

    title: str
    description: Optional[str] = None
    category: PropertyCategory
    listing_type: ListingType
    price: Decimal
    address: str
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, value):
        if not value.strip():
            raise ValueError("Title cannot be empty")
        return value.strip()

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, value):
        if value <= 0:
            raise ValueError("Price must be greater than zero")
        return value


# ─────────────────────────────────────────
# RESPONSE SCHEMAS (what the API returns)
# ─────────────────────────────────────────


class OwnerContactSchema(BaseModel):
    """
    Owner contact info shown to buyers on property detail page.
    Buyer sees this when they click into a single property.
    """

    full_name: str
    phone_number: Optional[str] = None
    email: str

    model_config = {"from_attributes": True}


class PropertyResponse(BaseModel):
    """
    Used for list view — GET /api/properties/
    No owner contact info shown here.
    """

    property_id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    description: Optional[str] = None
    category: PropertyCategory
    listing_type: ListingType
    price: Decimal
    address: str
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    media_urls: Optional[List[str]] = None
    listing_fee_paid: bool
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PropertyDetailResponse(BaseModel):
    """
    Used for single property view — GET /api/properties/{id}
    Includes owner contact info so buyer can reach out directly.
    """

    property_id: uuid.UUID
    owner_id: uuid.UUID
    title: str
    description: Optional[str] = None
    category: PropertyCategory
    listing_type: ListingType
    price: Decimal
    address: str
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    media_urls: Optional[List[str]] = None
    listing_fee_paid: bool
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    owner: OwnerContactSchema

    model_config = {"from_attributes": True}


class PaginatedPropertyResponse(BaseModel):
    """
    Used for all paginated list responses:
    GET /api/properties/
    GET /api/properties/me/listings
    """

    total: int
    skip: int
    limit: int
    data: List[PropertyResponse]

    model_config = {"from_attributes": True}
