from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models.payment import Payment, PaymentStatus


class PaymentRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, payment: Payment) -> Payment:
        """Insert a new payment record."""
        self.session.add(payment)
        self.session.commit()
        self.session.refresh(payment)
        return payment

    def get_by_tx_ref(self, tx_ref: str) -> Payment | None:
        """
        Find a payment by its transaction reference.
        Used in the webhook to identify which payment Chapa is reporting on.
        """
        return self.session.query(Payment).filter(Payment.tx_ref == tx_ref).first()

    def get_by_property_id(self, property_id: uuid.UUID) -> Payment | None:
        """
        Get the most recent payment for a property.
        Used to check if a property has a pending or successful payment.
        """
        return (
            self.session.query(Payment)
            .filter(Payment.property_id == property_id)
            .order_by(Payment.created_at.desc())
            .first()
        )

    def get_by_id(self, payment_id: uuid.UUID) -> Payment | None:
        """Get a single payment by its ID."""
        return self.session.query(Payment).filter(Payment.id == payment_id).first()

    def update_status(
        self,
        payment: Payment,
        status: PaymentStatus,
        chapa_response: str | None = None,
    ) -> Payment:
        """
        Update payment status after Chapa webhook fires.
        Also stores the raw Chapa response for audit trail.
        """
        payment.status = status
        if chapa_response:
            payment.chapa_response = chapa_response
        self.session.commit()
        self.session.refresh(payment)
        return payment
