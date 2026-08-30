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
        tx_id = event.transaction_id or event.id

        # 0. Idempotency Check: Avoid processing duplicate webhook events
        if tx_id:
            existing_tx = await db.execute(
                select(PaymentTransaction).where(
                    PaymentTransaction.transaction_id == tx_id,
                    PaymentTransaction.event_type == event_type,
                )
            )
            dup = existing_tx.scalar_one_or_none()
            if dup:
                logger.info(f"Duplicate RevenueCat webhook event ignored: transaction_id={tx_id}, event_type={event_type}")
                return dup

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

        # 2. Validate Product SKU & Determine Expiration Date
        allowed_products = {
            "vip_monthly",
            "vip-monthly",
            "vip_yearly",
            "vip-yearly",
            "vip_annual",
            "vip-annual",
            "vip_subscription",
            "vip-subscription",
            "vip_monthly:vip-monthly-plan",
            "vip_monthly:vip-yearly",
            "vip_monthly:vip-yearly-plan",
            "vip-monthly:vip-monthly-plan",
            "vip-yearly:vip-yearly-plan",
            "vip-annual:vip-annual-plan",
            "$rc_monthly",
            "$rc_annual",
            "monthly",
            "annual",
            "test_product",
            "rc_test_product",
        }
        raw_product_id = str(event.product_id).strip() if event.product_id else ""
        base_product_id = raw_product_id.split(":")[0].strip() if ":" in raw_product_id else raw_product_id
        plan_id = raw_product_id.split(":")[1].strip() if ":" in raw_product_id else ""

        is_valid_product = bool(
            raw_product_id in allowed_products
            or base_product_id in allowed_products
            or plan_id in allowed_products
            or "vip" in raw_product_id.lower()
            or "monthly" in raw_product_id.lower()
            or "yearly" in raw_product_id.lower()
            or "annual" in raw_product_id.lower()
        )
        if not is_valid_product and event.product_id:
            logger.warning(f"RevenueCat webhook received unknown/unsupported product_id: '{event.product_id}'")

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
            "TEST",
        }
        downgrade_events = {"EXPIRATION", "CANCELLATION", "REFUND", "BILLING_ISSUE"}

        if event_type in active_events:
            status = "ACTIVE"
            if user and is_valid_product:
                user.is_premium = True
                user.premium_until = expires_at or (datetime.now(timezone.utc) + timedelta(days=30))
                db.add(user)
            elif user and not is_valid_product:
                logger.warning(f"Prevented VIP grant for user {user.id}: product '{event.product_id}' is not an authorized VIP SKU")
        elif event_type in downgrade_events:
            if event_type == "REFUND":
                status = "REFUNDED"
                if user:
                    user.is_premium = False
                    user.premium_until = None
                    db.add(user)
            elif event_type == "CANCELLATION":
                status = "CANCELED"
                # User retains VIP access until the already paid premium_until timestamp expires
                if user and expires_at:
                    user.premium_until = expires_at
                    # Only mark as non-premium if premium_until has already passed
                    now_utc = datetime.now(timezone.utc)
                    if now_utc > expires_at:
                        user.is_premium = False
                    db.add(user)
            else:
                status = "EXPIRED"
                if user:
                    user.is_premium = False
                    user.premium_until = None
                    db.add(user)

        # 4. Extract Normalized Financial Attributes
        raw_price = event.price_in_purchased_currency if event.price_in_purchased_currency is not None else event.price
        amount_usd = float(raw_price) if raw_price is not None else None
        currency = event.currency.strip().upper() if event.currency else ("USD" if amount_usd is not None else None)
        store = event.store.strip().upper() if event.store else "PLAY_STORE"
        environment = event.environment.strip().upper() if event.environment else "PRODUCTION"
        purchased_at = ms_to_utc_datetime(event.purchased_at_ms)

        # 5. Log Payment Transaction
        transaction = PaymentTransaction(
            user_id=user.id if user else None,
            provider="revenuecat",
            product_id=event.product_id,
            transaction_id=tx_id,
            original_transaction_id=event.original_transaction_id,
            event_type=event_type,
            status=status,
            expires_at=expires_at,
            amount_usd=amount_usd,
            currency=currency,
            store=store,
            environment=environment,
            purchased_at=purchased_at,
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
        """Direct purchase sync endpoint called by client app upon purchase completion.
        
        CRITICAL SECURITY REQUIREMENT (SAFE RECONCILIATION ONLY):
        The /payments/sync endpoint acts solely as a client entitlement reconciliation method.
        It NEVER manufactures unverified VIP entitlement from client assertions alone.
        It queries server-side PaymentTransaction records created by authenticated RevenueCat webhooks.
        If a verified active transaction exists for this transaction_id, entitlement is reconciled.
        Otherwise, if no verified purchase record exists, the request is rejected.
        """
        # Valid product SKUs
        allowed_products = {
            "vip_monthly",
            "vip_yearly",
            "vip_annual",
            "vip_subscription",
            "$rc_monthly",
            "$rc_annual",
            "monthly",
            "annual",
            "test_product",
            "rc_test_product",
        }
        if request.product_id and request.product_id not in allowed_products:
            logger.warning(f"Sync attempt with unknown product ID: {request.product_id}")
            raise ValueError(f"Unknown or unsupported product ID: {request.product_id}")

        # Idempotency & Verified Transaction Lookup
        tx_res = await db.execute(
            select(PaymentTransaction).where(
                PaymentTransaction.transaction_id == request.transaction_id,
            )
        )
        existing_tx = tx_res.scalar_one_or_none()

        if existing_tx:
            if existing_tx.status in ("EXPIRED", "REFUNDED", "CANCELED"):
                logger.warning(f"Transaction ID {request.transaction_id} is in status {existing_tx.status}")
                user.is_premium = False
                user.premium_until = None
                await db.commit()
                await db.refresh(user)
                raise ValueError(f"Transaction is inactive or has been {existing_tx.status.lower()}.")

            # Ownership check
            if existing_tx.user_id is None:
                existing_tx.user_id = user.id
            elif existing_tx.user_id != user.id:
                logger.warning(
                    f"Transaction ID {request.transaction_id} belongs to user {existing_tx.user_id}, not {user.id}"
                )
                raise ValueError("Transaction belongs to another user account.")

            # Reconcile entitlement
            user.is_premium = True
            user.premium_until = existing_tx.expires_at
            await db.commit()
            await db.refresh(existing_tx)
            await db.refresh(user)
            logger.info(f"Reconciled verified subscription for user {user.id} via transaction {existing_tx.transaction_id}")
            return existing_tx

        # If no server-verified webhook transaction exists yet, reject unverified grant
        logger.warning(f"Sync attempt for unverified transaction ID {request.transaction_id} by user {user.id}")
        raise ValueError(
            f"No verified purchase found for transaction ID '{request.transaction_id}'. "
            "Entitlement requires server-side purchase verification."
        )


