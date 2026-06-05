import uuid
from enum import Enum as PyEnum

from sqlalchemy import (
    Boolean,
    Column,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import relationship

from app.db.base import Base, TimestampMixin


class PropertyCategory(PyEnum):
    RESIDENTIAL = "RESIDENTIAL"
    COMMERCIAL = "COMMERCIAL"
    INDUSTRIAL = "INDUSTRIAL"
    LAND = "LAND"


class ListingType(PyEnum):
    FOR_SALE = "FOR_SALE"
    FOR_RENT = "FOR_RENT"


class Property(Base, TimestampMixin):
    __tablename__ = "properties"

    property_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    title = Column(String(300), nullable=False)
    description = Column(String(750), nullable=True)
    category = Column(
        SQLEnum(PropertyCategory, name="property_category"), nullable=False
    )
    listing_type = Column(SQLEnum(ListingType, name="listing_type"), nullable=False)
    price = Column(Numeric(15, 2), nullable=False)
    address = Column(String(300), nullable=False)
    latitude = Column(Numeric(10, 8), nullable=True)
    longitude = Column(Numeric(11, 8), nullable=True)
    media_urls = Column(ARRAY(String), nullable=True)
    listing_fee_paid = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    owner = relationship("User", back_populates="properties")
    payments = relationship("Payment", back_populates="property", passive_deletes=True)

    def __repr__(self):
        return f"<Property {self.title} ({self.listing_type})>"
