import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import PaymentTransaction
from app.models.user import User
from app.schemas.payment import DirectPaymentSyncRequest, RevenueCatWebhookPayload

logger = logging.getLogger(__name__)


def ms_to_utc_datetime(ms: Optional[int]) -> Optional[datetime]:
    if not ms:
        return None
    try:
        return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    except Exception:
        return None


class PaymentService:
    @staticmethod
    async def process_revenuecat_webhook(
        db: AsyncSession, payload: RevenueCatWebhookPayload
    ) -> Optional[PaymentTransaction]:
        """Process real-time webhook payload from RevenueCat."""
        event = payload.event
        event_type = event.type.upper()
        app_user_id = event.app_user_id

        # 1. Resolve User
        user: Optional[User] = None
        if app_user_id:
            try:
                user_uuid = uuid.UUID(app_user_id)
                result = await db.execute(select(User).where(User.id == user_uuid))
                user = result.scalar_one_or_none()
            except ValueError:
                # Try finding by email if app_user_id is email format
                result = await db.execute(select(User).where(User.email == app_user_id))
                user = result.scalar_one_or_none()

        # 2. Determine Expiration Date
        expires_at = ms_to_utc_datetime(event.expiration_at_ms)
        if not expires_at and event_type in ("INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION"):
            expires_at = datetime.now(timezone.utc) + timedelta(days=30)

        # 3. Determine Subscription Status & Perform User Upgrade/Downgrade
        status = "ACTIVE"
        active_events = {
            "INITIAL_PURCHASE",
            "RENEWAL",
            "UNCANCELLATION",
            "PRODUCT_CHANGE",
            "SUBSCRIPTION_EXTENDED",
            "NON_RENEWING_PURCHASE",
        }
        downgrade_events = {"EXPIRATION", "CANCELLATION", "REFUND", "BILLING_ISSUE"}

        if event_type in active_events:
            status = "ACTIVE"
            if user:
                user.is_premium = True
                user.premium_until = expires_at
        elif event_type in downgrade_events:
            if event_type == "REFUND":
                status = "REFUNDED"
            elif event_type == "CANCELLATION":
                status = "CANCELED"
            else:
                status = "EXPIRED"

            if user:
                user.is_premium = False
                user.premium_until = None

        # 4. Log Payment Transaction
        transaction = PaymentTransaction(
            user_id=user.id if user else None,
            provider="revenuecat",
            product_id=event.product_id,
            transaction_id=event.transaction_id or event.id,
            original_transaction_id=event.original_transaction_id,
            event_type=event_type,
            status=status,
            expires_at=expires_at,
            raw_payload_json=json.dumps(payload.model_dump(), default=str),
        )

        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)
        if user:
            await db.refresh(user)

        logger.info(
            f"Processed RevenueCat webhook: event={event_type}, user_id={user.id if user else None}, status={status}"
        )
        return transaction

    @staticmethod
    async def sync_user_subscription(
        db: AsyncSession, user: User, request: DirectPaymentSyncRequest
    ) -> PaymentTransaction:
        """Direct purchase sync endpoint called by client app upon purchase completion."""
        expires_at = ms_to_utc_datetime(request.expires_at_ms)
        if not expires_at:
            expires_at = datetime.now(timezone.utc) + timedelta(days=30)

        user.is_premium = True
        user.premium_until = expires_at

        transaction = PaymentTransaction(
            user_id=user.id,
            provider="revenuecat_direct",
            product_id=request.product_id,
            transaction_id=request.transaction_id,
            event_type="DIRECT_SYNC",
            status="ACTIVE",
            expires_at=expires_at,
        )

        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)
        await db.refresh(user)

        logger.info(f"Direct subscription sync completed for user {user.id}")
        return transaction
