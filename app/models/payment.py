import uuid
import enum

from sqlalchemy import (
    Column,
    String,
    Enum,
    ForeignKey,
    Numeric,
    DateTime,
)

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import relationship

from datetime import datetime

from app.db.base import Base


class PaymentMethod(str, enum.Enum):
    CREDIT_CARD = "CREDIT_CARD"
    BANK_TRANSFER = "BANK_TRANSFER"
    MOBILE_WALLET = "MOBILE_WALLET"


class PaymentStatus(str, enum.Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class Payment(Base):
    __tablename__ = "payments"

    payment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)

    amount = Column(Numeric(10, 2), nullable=False)

    currency = Column(String(5), default="USD")

    payment_method = Column(Enum(PaymentMethod), nullable=False)

    gateway_txn_id = Column(String(200), unique=True, nullable=True)

    status = Column(Enum(PaymentStatus), nullable=False, default=PaymentStatus.PENDING)

    created_at = Column(DateTime, default=datetime.utcnow)

    confirmed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="payments")
