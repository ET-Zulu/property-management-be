from __future__ import annotations

import uuid

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.payment import Payment, PaymentStatus
from app.models.user import User


class PaymentRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, payment: Payment) -> Payment:
        """Insert a new payment record."""
        self.session.add(payment)
        self.session.commit()
        self.session.refresh(payment)
        return payment

    def count_successful_payments(self) -> int:
        return (
            self.session.query(func.count(Payment.id))
            .filter(Payment.status == PaymentStatus.SUCCESS)
            .scalar()
        )

    def count_distinct_successful_users(self) -> int:
        return (
            self.session.query(func.count(func.distinct(Payment.owner_id)))
            .filter(Payment.status == PaymentStatus.SUCCESS)
            .scalar()
        )

    def list_users_with_successful_payments(
        self,
        name: str | None = None,
        min_listings: int | None = None,
        max_listings: int | None = None,
        min_amount: int | None = None,
        max_amount: int | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[tuple[User, int]], int]:
        query = (
            self.session.query(
                User,
                func.count(Payment.id).label("listing_count"),
            )
            .join(User, User.user_id == Payment.owner_id)
            .filter(Payment.status == PaymentStatus.SUCCESS)
            .group_by(User.user_id)
        )

        if name:
            query = query.filter(User.full_name.ilike(f"%{name}%"))

        if min_listings is not None:
            query = query.having(func.count(Payment.id) >= min_listings)

        if max_listings is not None:
            query = query.having(func.count(Payment.id) <= max_listings)

        if min_amount is not None:
            query = query.having(func.count(Payment.id) * 250 >= min_amount)

        if max_amount is not None:
            query = query.having(func.count(Payment.id) * 250 <= max_amount)

        total = query.count()

        results = (
            query.order_by(User.full_name.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )

        return results, total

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
