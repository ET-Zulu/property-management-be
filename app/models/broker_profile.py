import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin

class BrokerProfile(Base, TimestampMixin):
    __tablename__ = "broker_profiles"
    
    broker_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, unique=True)
    
    # License information
    license_number = Column(String(50), nullable=False)
    license_expiry_date = Column(DateTime, nullable=False)
    jurisdiction = Column(String(100), nullable=False)
    license_document_url = Column(String(500), nullable=True)
    
    # Verification status (matches API spec)
    verification_status = Column(SQLEnum("PENDING", "VERIFIED", "REJECTED", "SUSPENDED", name="verification_status"), default="PENDING")
    verified_at = Column(DateTime, nullable=True)
    rejection_reason = Column(String(500), nullable=True)
    
    # Relationships
    user = relationship("User", backref="broker_profile")
    
    def is_verified(self) -> bool:
        """Check if broker can bid on auctions"""
        return self.verification_status == "VERIFIED"
    
    def __repr__(self):
        return f"<BrokerProfile user_id={self.user_id} status={self.verification_status}>"