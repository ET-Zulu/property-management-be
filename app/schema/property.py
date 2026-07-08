from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, condecimal, field_validator

from app.models.property import ListingType, PropertyCategory


# Database limits

TITLE_MAX_LENGTH = 300
DESCRIPTION_MAX_LENGTH = 750
ADDRESS_MAX_LENGTH = 300


# Numeric(15,2)
PriceDecimal = condecimal(
    gt=0,
    max_digits=15,
    decimal_places=2,
)


# Numeric(10,8)
LatitudeDecimal = condecimal(
    ge=-90,
    le=90,
    max_digits=10,
    decimal_places=8,
)


# Numeric(11,8)
LongitudeDecimal = condecimal(
    ge=-180,
    le=180,
    max_digits=11,
    decimal_places=8,
)



class PropertyCreateSchema(BaseModel):
    """
    Used for POST /api/properties/
    """

    title: str = Field(..., min_length=1, max_length=TITLE_MAX_LENGTH)

    description: Optional[str] = Field(
        None,
        max_length=DESCRIPTION_MAX_LENGTH,
    )

    category: PropertyCategory

    listing_type: ListingType

    price: PriceDecimal

    address: str = Field(
        ...,
        min_length=1,
        max_length=ADDRESS_MAX_LENGTH,
    )

    latitude: Optional[LatitudeDecimal] = None

    longitude: Optional[LongitudeDecimal] = None


    @field_validator("title", "address")
    @classmethod
    def strip_required_strings(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value


    @field_validator("description")
    @classmethod
    def strip_description(cls, value):
        return value.strip() if value else value



class PropertyUpdateSchema(BaseModel):
    """
    Used for PATCH /api/properties/{id}
    """

    title: Optional[str] = Field(
        None,
        min_length=1,
        max_length=TITLE_MAX_LENGTH,
    )

    description: Optional[str] = Field(
        None,
        max_length=DESCRIPTION_MAX_LENGTH,
    )

    category: Optional[PropertyCategory] = None

    listing_type: Optional[ListingType] = None

    price: Optional[PriceDecimal] = None

    address: Optional[str] = Field(
        None,
        min_length=1,
        max_length=ADDRESS_MAX_LENGTH,
    )

    latitude: Optional[LatitudeDecimal] = None

    longitude: Optional[LongitudeDecimal] = None


    @field_validator("title", "address")
    @classmethod
    def strip_optional_strings(cls, value):

        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value


    @field_validator("description")
    @classmethod
    def strip_description(cls, value):
        return value.strip() if value else value



class PropertyReplaceSchema(BaseModel):
    """
    Used for PUT /api/properties/{id}
    """

    title: str = Field(
        ...,
        min_length=1,
        max_length=TITLE_MAX_LENGTH,
    )

    description: Optional[str] = Field(
        None,
        max_length=DESCRIPTION_MAX_LENGTH,
    )

    category: PropertyCategory

    listing_type: ListingType

    price: PriceDecimal

    address: str = Field(
        ...,
        min_length=1,
        max_length=ADDRESS_MAX_LENGTH,
    )

    latitude: Optional[LatitudeDecimal] = None

    longitude: Optional[LongitudeDecimal] = None


    @field_validator("title", "address")
    @classmethod
    def strip_required_strings(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value


    @field_validator("description")
    @classmethod
    def strip_description(cls, value):
        return value.strip() if value else value


class OwnerContactSchema(BaseModel):

    full_name: str
    phone_number: Optional[str] = None
    email: str

    model_config = ConfigDict(from_attributes=True)



class PropertyResponse(BaseModel):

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


    model_config = ConfigDict(from_attributes=True)



class PropertyDetailResponse(BaseModel):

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


    model_config = ConfigDict(from_attributes=True)



class PaginatedPropertyResponse(BaseModel):

    total: int
    skip: int
    limit: int
    data: List[PropertyResponse]


    model_config = ConfigDict(from_attributes=True)