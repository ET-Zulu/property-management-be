import uuid
from sqlalchemy import Column, String, ForeignKey, JSON, DateTime, Enum as SQLEnum, Index
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.sql import func
from app.db.base import Base

class EventType:
    BID_PLACED = "BID_PLACED"
    BID_REJECTED = "BID_REJECTED"
    BID_DISQUALIFIED = "BID_DISQUALIFIED"
    AUCTION_CREATED = "AUCTION_CREATED"
    AUCTION_AWARDED = "AUCTION_AWARDED"
    AUCTION_CLOSED = "AUCTION_CLOSED"
    LISTING_PUBLISHED = "LISTING_PUBLISHED"
    LISTING_REJECTED = "LISTING_REJECTED"
    PAYMENT_CONFIRMED = "PAYMENT_CONFIRMED"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    BROKER_VERIFIED = "BROKER_VERIFIED"
    BROKER_REJECTED = "BROKER_REJECTED"
    MESSAGE_SENT = "MESSAGE_SENT"
    COMMISSION_COLLECTED = "COMMISSION_COLLECTED"

EVENT_TYPES_LIST = [
    EventType.BID_PLACED, EventType.BID_REJECTED, EventType.BID_DISQUALIFIED,
    EventType.AUCTION_CREATED, EventType.AUCTION_AWARDED, EventType.AUCTION_CLOSED,
    EventType.LISTING_PUBLISHED, EventType.LISTING_REJECTED,
    EventType.PAYMENT_CONFIRMED, EventType.PAYMENT_FAILED,
    EventType.BROKER_VERIFIED, EventType.BROKER_REJECTED,
    EventType.MESSAGE_SENT, EventType.COMMISSION_COLLECTED,
]

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    log_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type = Column(SQLEnum(*EVENT_TYPES_LIST, name="event_type"), nullable=False)
    actor_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    entity_type = Column(String(50), nullable=False)  # bid, auction, listing, payment, broker, message
    entity_id = Column(UUID(as_uuid=True), nullable=False)
    
    # Full snapshot of event state (JSON)
    event_payload = Column(JSON, nullable=False)
    
    # SHA-256 hash for bid integrity verification (SRS REQ-1.3)
    bid_hash = Column(String(256), nullable=True)
    
    # Request metadata
    ip_address = Column(INET, nullable=True)
    user_agent = Column(String(500), nullable=True)
    
    event_time = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    
    # Composite indexes for performance (SRS requirement)
    __table_args__ = (
        Index("ix_audit_logs_entity", "entity_type", "entity_id"),
        Index("ix_audit_logs_event_time", "event_time"),
        Index("ix_audit_logs_event_type", "event_type"),
        Index("ix_audit_logs_actor", "actor_id"),
    )
    
    def __repr__(self):
        return f"<AuditLog {self.log_id} - {self.event_type}>"
