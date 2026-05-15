import uuid
from sqlalchemy import Column, String, Numeric, ForeignKey, Enum as SQLEnum, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class FeeType:
    LISTING_FEE = "LISTING_FEE"
    BID_FEE = "BID_FEE"
    MATCHING_FEE = "MATCHING_FEE"
    COMMISSION = "COMMISSION"

class PaymentStatus:
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"

class PaymentMethod:
    CREDIT_CARD = "CREDIT_CARD"
    BANK_TRANSFER = "BANK_TRANSFER"
    MOBILE_WALLET = "MOBILE_WALLET"

class Payment(Base):
    __tablename__ = "payments"
    
    payment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False)
    
    fee_type = Column(SQLEnum(FeeType.LISTING_FEE, FeeType.BID_FEE,
                             FeeType.MATCHING_FEE, FeeType.COMMISSION,
                             name="fee_type"), nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=False)  # property_id, auction_id, or bid_id
    
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(5), default="USD", nullable=False)
    payment_method = Column(SQLEnum(PaymentMethod.CREDIT_CARD, PaymentMethod.BANK_TRANSFER,
                                   PaymentMethod.MOBILE_WALLET, name="payment_method"), nullable=False)
    
    gateway_txn_id = Column(String(200), unique=True, nullable=True)
    status = Column(SQLEnum(PaymentStatus.PENDING, PaymentStatus.CONFIRMED,
                           PaymentStatus.FAILED, PaymentStatus.REFUNDED,
                           name="payment_status"), default=PaymentStatus.PENDING, nullable=False)
    
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    confirmed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="payments")
    
    def __repr__(self):
        return f"<Payment {self.payment_id} - {self.fee_type}: ${self.amount}>"
