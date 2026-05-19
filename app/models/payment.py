from __future__ import annotations

import uuid
from enum import Enum as PyEnum

from sqlalchemy import Column, ForeignKey, Numeric, String, Text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.base import Base, TimestampMixin


class PaymentStatus(PyEnum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # which property this payment is for
    property_id = Column(
        UUID(as_uuid=True),
        ForeignKey("properties.property_id", ondelete="CASCADE"),
        nullable=False,
    )

    # who paid
    owner_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )

    # unique transaction reference we generate and send to Chapa
    # used to identify the payment in the webhook
    tx_ref = Column(String(100), unique=True, nullable=False)

    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(10), nullable=False, default="ETB")

    status = Column(
        SQLEnum(PaymentStatus, name="payment_status"),
        nullable=False,
        default=PaymentStatus.PENDING,
    )

    # full JSON response from Chapa stored as text for audit trail
    chapa_response = Column(Text, nullable=True)

    # relationships
    property = relationship("Property", back_populates="payments")
    owner = relationship("User", back_populates="payments")

    def __repr__(self):
        return f"<Payment {self.tx_ref} {self.status}>"
