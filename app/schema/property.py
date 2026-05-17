from pydantic import BaseModel
from decimal import Decimal
from typing import List, Optional

from app.models.property import (
    PropertyCategory,
    ListingType,
)


class PropertyCreate(BaseModel):
    category: PropertyCategory
    listing_type: ListingType
    base_price: Decimal
    address_text: str
    latitude: Decimal
    longitude: Decimal
    media_urls: Optional[List[str]] = []


class PropertyResponse(PropertyCreate):
    property_id: str
    owner_id: str
    listing_fee_paid: bool

    class Config:
        from_attributes = True
