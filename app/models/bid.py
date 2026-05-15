import uuid
from sqlalchemy import Column, String, Numeric, Integer, ForeignKey, Enum as SQLEnum, Boolean, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin

class BidStatus:
    ACTIVE = "ACTIVE"
    OUTBID = "OUTBID"
    WINNER = "WINNER"
    DISQUALIFIED = "DISQUALIFIED"

class Bid(Base, TimestampMixin):
    __tablename__ = "bids"
    
    bid_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    auction_id = Column(UUID(as_uuid=True), ForeignKey("auctions.auction_id", ondelete="CASCADE"), nullable=False)
    broker_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False)
    
    proposed_price = Column(Numeric(15, 2), nullable=False)
    validity_period_days = Column(Integer, nullable=False)  # Per API spec
    
    # Encrypted buyer proof document (SRS REQ-2.1.2)
    buyer_proof_encrypted = Column(Text, nullable=True)
    buyer_proof_iv = Column(String(32), nullable=True)  # AES-256 initialization vector
    
    status = Column(SQLEnum(BidStatus.ACTIVE, BidStatus.OUTBID,
                           BidStatus.WINNER, BidStatus.DISQUALIFIED,
                           name="bid_status"), default=BidStatus.ACTIVE, nullable=False)
    
    participation_fee_paid = Column(Boolean, default=False, nullable=False)
    audit_hash = Column(String(256), nullable=True)  # SHA-256 per SRS REQ-1.3
    
    # For optimistic locking (SRS REQ-2.2)
    version = Column(Integer, default=1, nullable=False)
    
    # Broker alias for anonymized display (API spec: "Broker #3")
    broker_alias = Column(String(50), nullable=True)
    
    # Relationships
    auction = relationship("Auction", back_populates="bids")
    broker = relationship("User", back_populates="bids")
    
    def __repr__(self):
        return f"<Bid {self.bid_id} - ${self.proposed_price}>"
