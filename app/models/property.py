import uuid
from sqlalchemy import Column, String, Numeric, Boolean, JSON, ForeignKey, Enum as SQLEnum, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin

class PropertyCategory:
    RESIDENTIAL = "RESIDENTIAL"
    COMMERCIAL = "COMMERCIAL"
    INDUSTRIAL = "INDUSTRIAL"
    LAND = "LAND"

class ListingType:
    FOR_SALE = "FOR_SALE"
    FOR_RENT = "FOR_RENT"

class PropertyStatus:
    DRAFT = "DRAFT"
    PENDING_REVIEW = "PENDING_REVIEW"
    ACTIVE = "ACTIVE"
    AWARDED = "AWARDED"
    ARCHIVED = "ARCHIVED"

class Property(Base, TimestampMixin):
    __tablename__ = "properties"
    
    property_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    
    # Property details
    category = Column(SQLEnum(PropertyCategory.RESIDENTIAL, PropertyCategory.COMMERCIAL, 
                              PropertyCategory.INDUSTRIAL, PropertyCategory.LAND, name="property_category"), nullable=False)
    listing_type = Column(SQLEnum(ListingType.FOR_SALE, ListingType.FOR_RENT, name="listing_type"), nullable=False)
    base_price = Column(Numeric(15, 2), nullable=False)
    
    # Location
    address_text = Column(String, nullable=False)
    latitude = Column(Numeric(10, 8), nullable=False)
    longitude = Column(Numeric(11, 8), nullable=False)
    
    # Media and documents
    media_urls = Column(JSON, nullable=True)  # Array of photo/video URLs
    ownership_documents = Column(JSON, nullable=True)  # Array of document URLs
    
    # Status and fees
    status = Column(SQLEnum(PropertyStatus.DRAFT, PropertyStatus.PENDING_REVIEW, 
                           PropertyStatus.ACTIVE, PropertyStatus.AWARDED, 
                           PropertyStatus.ARCHIVED, name="property_status"), default=PropertyStatus.DRAFT)
    listing_fee_paid = Column(Boolean, default=False)
    
    # Auction settings
    auction_duration_days = Column(Integer, nullable=True)  # 7, 14, or 30 days
    
    # Relationships
    owner = relationship("User", backref="properties")
    auction = relationship("Auction", back_populates="property", uselist=False)
    
    def __repr__(self):
        return f"<Property {self.property_id} by {self.owner_id}>"