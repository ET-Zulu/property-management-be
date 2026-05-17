from pydantic import BaseModel
from decimal import Decimal

from app.models.payment import (
    PaymentMethod,
    PaymentStatus,
)


class PaymentCreate(BaseModel):
    amount: Decimal
    payment_method: PaymentMethod


class PaymentResponse(BaseModel):
    payment_id: str
    amount: Decimal
    currency: str
    status: PaymentStatus

    class Config:
        from_attributes = True
