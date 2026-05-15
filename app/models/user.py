import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import bcrypt
from app.db.base import Base, TimestampMixin

# Role enum - matches your API spec exactly
class UserRole:
    OWNER = "OWNER"
    BROKER = "BROKER"
    ADMIN = "ADMIN"

class User(Base, TimestampMixin):
    __tablename__ = "users"
    
    # Primary Key - unique identifier for every user
    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Personal information
    full_name = Column(String(200), nullable=False)
    email = Column(String(320), unique=True, nullable=False, index=True)
    phone_number = Column(String(30), nullable=True)
    
    # Authentication - password is hashed, never stored as plain text!
    password_hash = Column(String(256), nullable=False)
    
    # User role - determines what actions they can perform
    role = Column(SQLEnum(UserRole.OWNER, UserRole.BROKER, UserRole.ADMIN, name="user_role"), nullable=False)
    
    # Account status - soft delete (marked inactive instead of actually deleting)
    is_active = Column(Boolean, default=True)
    
    # Broker-specific fields (only used if role = BROKER)
    # These match SRS REQ-2.1.1 - admin must approve before bidding
    license_number = Column(String(50), nullable=True)
    license_status = Column(SQLEnum("PENDING", "VERIFIED", "REJECTED", name="license_status"), default="PENDING")
    
    # Password methods
    def set_password(self, password: str):
        """Hash the password using bcrypt before storing"""
        # 12 rounds is the recommended balance of security and speed
        salt = bcrypt.gensalt(rounds=12)
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def check_password(self, password: str) -> bool:
        """Verify that the provided password matches the stored hash"""
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))
    
    def is_broker_verified(self) -> bool:
        """Check if broker license is approved (for SRS REQ-2.1.1)"""
        return self.role == UserRole.BROKER and self.license_status == "VERIFIED"
    
    # Relationships
    bids = relationship("Bid", foreign_keys="Bid.broker_id", back_populates="broker")
    payments = relationship("Payment", back_populates="user")
    
    def __repr__(self):
        return f"<User {self.email} ({self.role})>"