from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.models.user import User
from app.repositories.payment_repository import PaymentRepository
from app.repositories.property_repository import PropertyRepository
from app.schema.payment import InitiatePaymentResponse, PaymentStatusResponse
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


# ─────────────────────────────────────────
# DEPENDENCY
# ─────────────────────────────────────────


def get_payment_service(db: Session = Depends(get_db)) -> PaymentService:
    return PaymentService(
        payment_repo=PaymentRepository(db),
        property_repo=PropertyRepository(db),
    )


# ─────────────────────────────────────────
# INITIATE PAYMENT
# ─────────────────────────────────────────


@router.post(
    "/properties/{property_id}/pay",
    response_model=InitiatePaymentResponse,
    status_code=status.HTTP_200_OK,
    summary="Initiate listing fee payment",
    description="""
    Owner initiates payment for the listing fee.
    Returns a Chapa checkout URL — redirect the owner to this URL to complete payment.
    Property stays inactive until payment is confirmed via webhook.
    """,
)
async def initiate_payment(
    property_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: PaymentService = Depends(get_payment_service),
):
    return await service.initiate_payment(
        property_id=property_id,
        current_user=current_user,
    )


# ─────────────────────────────────────────
# WEBHOOK GET — Chapa redirects here after payment
# Chapa sends: ?trx_ref=...&ref_id=...&status=success
# ─────────────────────────────────────────


@router.get(
    "/webhook",
    status_code=status.HTTP_200_OK,
    include_in_schema=False,  # hide from Swagger
)
async def payment_webhook_get(
    request: Request,
    service: PaymentService = Depends(get_payment_service),
):
    """
    Chapa calls this with GET after payment completes.
    Query params: trx_ref, ref_id, status
    We verify the payment directly with Chapa API — never trust query params alone.
    """
    params = dict(request.query_params)

    tx_ref = params.get("trx_ref") or params.get("tx_ref")
    chapa_status = params.get("status")

    return await service.handle_webhook(
        payload={"tx_ref": tx_ref, "status": chapa_status},
        chapa_signature=None,  # GET requests don't have signatures
    )


# ─────────────────────────────────────────
# WEBHOOK POST — Chapa server-to-server callback
# ─────────────────────────────────────────


@router.post(
    "/webhook",
    status_code=status.HTTP_200_OK,
    include_in_schema=False,  # hide from Swagger
)
async def payment_webhook_post(
    request: Request,
    chapa_signature: str | None = Header(None, alias="Chapa-Signature"),
    service: PaymentService = Depends(get_payment_service),
):
    """
    Chapa server-to-server POST webhook after payment completes.
    Verifies signature, confirms with Chapa API, activates property.
    """
    payload = await request.json()

    return await service.handle_webhook(
        payload=payload,
        chapa_signature=chapa_signature,
    )


# ─────────────────────────────────────────
# GET PAYMENT STATUS
# ─────────────────────────────────────────


@router.get(
    "/properties/{property_id}/payment-status",
    response_model=PaymentStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Get payment status for a property",
    description="Owner checks whether their listing fee payment went through.",
)
def get_payment_status(
    property_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: PaymentService = Depends(get_payment_service),
):
    return service.get_payment_status(
        property_id=property_id,
        current_user=current_user,
    )
