import uuid
from sqlalchemy import Column, String, DateTime, Numeric, ForeignKey, Enum as SQLEnum, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin

class AuctionStatus:
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    AWARDED = "AWARDED"
    CANCELLED = "CANCELLED"

class Auction(Base, TimestampMixin):
    __tablename__ = "auctions"
    
    auction_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    property_id = Column(UUID(as_uuid=True), ForeignKey("properties.property_id", ondelete="RESTRICT"), nullable=False, unique=True)
    
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(SQLEnum(AuctionStatus.ACTIVE, AuctionStatus.EXPIRED,
                           AuctionStatus.AWARDED, AuctionStatus.CANCELLED,
                           name="auction_status"), default=AuctionStatus.ACTIVE, nullable=False)
    
    highest_bid_price = Column(Numeric(15, 2), nullable=True)
    bid_count = Column(Integer, default=0, nullable=False)
    winning_bid_id = Column(UUID(as_uuid=True), nullable=True)
    
    # Exclusivity days from API spec
    exclusivity_days = Column(Integer, default=30, nullable=False)
    
    # Relationships
    property = relationship("Property", back_populates="auction", uselist=False)
    bids = relationship("Bid", back_populates="auction", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="auction", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Auction {self.auction_id} - {self.status}>"
