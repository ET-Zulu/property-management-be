import uuid
import enum

from sqlalchemy import (
    Column,
    String,
    Enum,
    ForeignKey,
    Numeric,
    Boolean,
    Text,
    JSON,
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.base import Base


class PropertyCategory(str, enum.Enum):
    RESIDENTIAL = "RESIDENTIAL"
    COMMERCIAL = "COMMERCIAL"
    INDUSTRIAL = "INDUSTRIAL"
    LAND = "LAND"


class ListingType(str, enum.Enum):
    FOR_SALE = "FOR_SALE"
    FOR_RENT = "FOR_RENT"


class Property(Base):
    __tablename__ = "properties"

    property_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)

    category = Column(Enum(PropertyCategory), nullable=False)

    listing_type = Column(Enum(ListingType), nullable=False)

    base_price = Column(Numeric(15, 2), nullable=False)

    address_text = Column(Text, nullable=False)

    latitude = Column(Numeric(10, 8), nullable=False)

    longitude = Column(Numeric(11, 8), nullable=False)

    media_urls = Column(JSON, nullable=True)

    listing_fee_paid = Column(Boolean, default=False)

    owner = relationship("User", back_populates="properties")
