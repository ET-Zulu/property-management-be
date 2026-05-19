from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from app.models.payment import PaymentStatus


class InitiatePaymentResponse(BaseModel):
    """
    Returned to the owner after calling POST /properties/{id}/pay.
    Frontend redirects the owner to checkout_url to complete payment.
    """

    message: str
    tx_ref: str
    amount: Decimal
    currency: str
    checkout_url: str


class PaymentStatusResponse(BaseModel):
    """
    Returned when querying payment status.
    Payment model uses `id` as the primary key field name,
    so we alias it to `payment_id` for a cleaner API response.
    """

    payment_id: uuid.UUID = Field(alias="id")
    property_id: uuid.UUID
    tx_ref: str
    amount: Decimal
    currency: str
    status: PaymentStatus
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
    }
