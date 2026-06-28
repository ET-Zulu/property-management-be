from __future__ import annotations

import hashlib
import hmac
import json
import os
import uuid
from decimal import Decimal

import httpx
from dotenv import load_dotenv
from fastapi import HTTPException, status

from app.models.payment import Payment, PaymentStatus
from app.models.user import User
from app.repositories.payment_repository import PaymentRepository
from app.repositories.property_repository import PropertyRepository
from app.services.telegram_service import TelegramService

load_dotenv()

# ─────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────

CHAPA_SECRET_KEY = os.getenv("CHAPA_SECRET_KEY")
CHAPA_WEBHOOK_SECRET = os.getenv("CHAPA_WEBHOOK_SECRET")
CHAPA_BASE_URL = "https://api.chapa.co/v1"
LISTING_FEE = Decimal("1.00")  # fixed listing fee in ETB
CURRENCY = "ETB"


class PaymentService:
    def __init__(
        self,
        payment_repo: PaymentRepository,
        property_repo: PropertyRepository,
    ):
        self.payment_repo = payment_repo
        self.property_repo = property_repo
        self.telegram_service = TelegramService()

    # ─────────────────────────────────────────
    # INITIATE PAYMENT
    # ─────────────────────────────────────────

    async def initiate_payment(
        self,
        property_id: uuid.UUID,
        current_user: User,
    ) -> dict:
        """
        Initiate a Chapa payment for the listing fee.

        Flow:
        1. Check property exists and belongs to current user
        2. Check it hasn't already been paid
        3. Check no pending payment already in progress
        4. Generate unique tx_ref under 50 chars
        5. Call Chapa initialize API
        6. Save Payment record with PENDING status
        7. Return checkout_url for frontend to redirect owner to
        """
        # ── fetch property ────────────────────────────────────────
        existing_property = self.property_repo.get_by_id_without_owner(property_id)

        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        # only the owner can pay for their listing
        if existing_property.owner_id != current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to pay for this listing",
            )

        # ── check already paid ────────────────────────────────────
        if existing_property.listing_fee_paid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Listing fee already paid for this property",
            )

        # ── check no pending payment already in progress ──────────
        existing_payment = self.payment_repo.get_by_property_id(property_id)
        if existing_payment and existing_payment.status == PaymentStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A payment is already in progress for this property. "
                "Complete or cancel it before starting a new one.",
            )

        # ── generate unique tx_ref under 50 chars ────────────────
        # format: lst-{first 8 chars of property_id}-{first 8 chars of random uuid}
        # example: lst-0e44d64c-344c333a = 21 chars, well under 50
        tx_ref = f"lst-{str(property_id)[:8]}-{str(uuid.uuid4())[:8]}"

        # ── call Chapa initialize API ─────────────────────────────
        chapa_payload = {
            "amount": str(LISTING_FEE),
            "currency": CURRENCY,
            "tx_ref": tx_ref,
            "email": current_user.email,
            "first_name": current_user.full_name.split()[0],
            "last_name": (
                current_user.full_name.split()[-1]
                if len(current_user.full_name.split()) > 1
                else current_user.full_name
            ),
            "title": "Property Listing Fee",
            "description": f"Listing fee for property: {existing_property.title}",
            "callback_url": os.getenv("CHAPA_CALLBACK_URL"),
            "return_url": os.getenv("CHAPA_RETURN_URL"),
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{CHAPA_BASE_URL}/transaction/initialize",
                json=chapa_payload,
                headers={
                    "Authorization": f"Bearer {CHAPA_SECRET_KEY}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Chapa payment initialization failed: {response.text}",
            )

        chapa_data = response.json()

        if chapa_data.get("status") != "success":
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Chapa error: {chapa_data.get('message', 'Unknown error')}",
            )

        checkout_url = chapa_data["data"]["checkout_url"]

        # ── save pending payment record ───────────────────────────
        payment = Payment(
            property_id=property_id,
            owner_id=current_user.user_id,
            tx_ref=tx_ref,
            amount=LISTING_FEE,
            currency=CURRENCY,
            status=PaymentStatus.PENDING,
        )
        self.payment_repo.create(payment)

        return {
            "message": "Payment initiated. Redirect the owner to the checkout URL.",
            "tx_ref": tx_ref,
            "amount": LISTING_FEE,
            "currency": CURRENCY,
            "checkout_url": checkout_url,
        }

    # ─────────────────────────────────────────
    # HANDLE WEBHOOK
    # ─────────────────────────────────────────

    async def handle_webhook(
        self,
        payload: dict,
        chapa_signature: str | None,
    ) -> dict:
        """
        Handle Chapa webhook after payment completes.
        Called by both GET (redirect) and POST (server callback).

        Flow:
        1. Verify webhook signature (POST only — GET has no signature)
        2. Find the payment by tx_ref
        3. Verify payment directly with Chapa API — never trust payload alone
        4. Update payment status
        5. If success → activate property (is_active=True, listing_fee_paid=True)
        6. If failed  → mark payment FAILED, property stays inactive
        """
        # ── verify signature for POST webhooks only ───────────────
        # GET redirects from Chapa never include a signature
        # so only verify when a signature is actually present
        if chapa_signature and not self._verify_webhook_signature(
            payload, chapa_signature
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid webhook signature",
            )

        tx_ref = payload.get("tx_ref") or payload.get("trx_ref")

        if not tx_ref:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing tx_ref in webhook payload",
            )

        # ── find payment ──────────────────────────────────────────
        payment = self.payment_repo.get_by_tx_ref(tx_ref)

        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Payment with tx_ref '{tx_ref}' not found",
            )

        # skip if already processed — Chapa may send duplicate webhooks
        if payment.status != PaymentStatus.PENDING:
            return {"message": "Payment already processed"}

        # ── verify directly with Chapa API ────────────────────────
        # never trust the webhook payload alone
        verified_data = await self._verify_payment_with_chapa(tx_ref)
        chapa_status = verified_data.get("status")

        # ── update payment and property ───────────────────────────
        if chapa_status == "success":
            self.payment_repo.update_status(
                payment,
                PaymentStatus.SUCCESS,
                chapa_response=json.dumps(verified_data),
            )

            # activate the property — now visible to buyers
            existing_property = self.property_repo.get_by_id_without_owner(
                payment.property_id
            )
            if existing_property:
                self.property_repo.update(
                    existing_property,
                    {
                        "is_active": True,
                        "listing_fee_paid": True,
                    },
                )
                
                # Post to Telegram channel
                await self.telegram_service.send_property_to_channel(existing_property)

            return {"message": "Payment successful. Property is now live."}

        else:
            self.payment_repo.update_status(
                payment,
                PaymentStatus.FAILED,
                chapa_response=json.dumps(verified_data),
            )
            return {"message": "Payment failed. Property remains inactive."}

    # ─────────────────────────────────────────
    # GET PAYMENT STATUS
    # ─────────────────────────────────────────

    def get_payment_status(
        self,
        property_id: uuid.UUID,
        current_user: User,
    ) -> Payment:
        """
        Get the latest payment status for a property.
        Owner can check if their payment went through.
        """
        existing_property = self.property_repo.get_by_id_without_owner(property_id)

        if not existing_property:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Property not found",
            )

        if existing_property.owner_id != current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to view this payment",
            )

        payment = self.payment_repo.get_by_property_id(property_id)

        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No payment found for this property",
            )

        return payment

    # ─────────────────────────────────────────
    # PRIVATE HELPERS
    # ─────────────────────────────────────────

    def _verify_webhook_signature(
        self,
        payload: dict,
        chapa_signature: str,
    ) -> bool:
        """
        Verify HMAC-SHA256 signature from Chapa POST webhook.
        Only called when chapa_signature is present.
        """
        if not CHAPA_WEBHOOK_SECRET:
            return True

        payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        expected_signature = hmac.new(
            CHAPA_WEBHOOK_SECRET.encode("utf-8"),
            payload_bytes,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(expected_signature, chapa_signature)

    async def _verify_payment_with_chapa(self, tx_ref: str) -> dict:
        """
        Verify payment status directly with Chapa API.
        GET https://api.chapa.co/v1/transaction/verify/{tx_ref}
        Always call this — never trust webhook payload alone.
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{CHAPA_BASE_URL}/transaction/verify/{tx_ref}",
                headers={
                    "Authorization": f"Bearer {CHAPA_SECRET_KEY}",
                },
                timeout=30.0,
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Chapa verification failed: {response.text}",
            )

        return response.json().get("data", {})
