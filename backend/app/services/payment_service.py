import asyncio
import base64
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2 import service_account
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.payment import PaymentTransaction
from app.models.user import User
from app.schemas.payment import (
    DirectPaymentSyncRequest,
    GooglePlayRTDNPayload,
    GooglePlayVerifyRequest,
)

logger = logging.getLogger(__name__)

ANDROID_PUBLISHER_SCOPE = "https://www.googleapis.com/auth/androidpublisher"
ANDROID_PUBLISHER_BASE_URL = "https://androidpublisher.googleapis.com/androidpublisher/v3"

# Strict server-authoritative SKU & Play Console base plan allowlist
ALLOWED_VIP_PRODUCTS = frozenset({
    "vip_monthly",
    "vip-monthly-plan",
    "vip_monthly:vip-monthly-plan",
    "vip-yearly",
    "vip_monthly:vip-yearly",
    "vip_yearly",
    "vip_annual",
    "vip-annual",
    "vip_subscription",
    "vip-subscription",
    "monthly",
    "annual",
})

# Google Play RTDN SubscriptionNotification.notificationType mapping
RTDN_NOTIFICATION_TYPE_MAP: Dict[int, str] = {
    1: "UNCANCELLATION",   # SUBSCRIPTION_RECOVERED
    2: "RENEWAL",          # SUBSCRIPTION_RENEWED
    3: "CANCELLATION",     # SUBSCRIPTION_CANCELED
    4: "INITIAL_PURCHASE", # SUBSCRIPTION_PURCHASED
    5: "BILLING_ISSUE",    # SUBSCRIPTION_ON_HOLD
    6: "RENEWAL",          # SUBSCRIPTION_IN_GRACE_PERIOD
    7: "UNCANCELLATION",   # SUBSCRIPTION_RESTARTED
    10: "BILLING_ISSUE",   # SUBSCRIPTION_PAUSED
    12: "REFUND",          # SUBSCRIPTION_REVOKED
    13: "EXPIRATION",      # SUBSCRIPTION_EXPIRED
}


def is_valid_vip_product(product_id: Optional[str]) -> bool:
    """Validate product SKU or Play Console product_id:base_plan_id against allowlist."""
    if not product_id or not isinstance(product_id, str):
        return False
    raw = product_id.strip()
    if raw in ALLOWED_VIP_PRODUCTS:
        return True
    if ":" in raw:
        base_product, plan_id = [part.strip() for part in raw.split(":", 1)]
        return base_product in ALLOWED_VIP_PRODUCTS or plan_id in ALLOWED_VIP_PRODUCTS
    return False


def parse_rfc3339_utc(timestamp_str: Optional[str]) -> Optional[datetime]:
    """Parse RFC 3339 timestamp string returned by Google Play API into UTC datetime."""
    if not timestamp_str or not isinstance(timestamp_str, str):
        return None
    try:
        normalized = timestamp_str.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _load_service_account_info() -> Dict[str, Any]:
    """Load Google Play Service Account JSON from env var or file path."""
    if settings.GOOGLE_PLAY_SERVICE_ACCOUNT_JSON and settings.GOOGLE_PLAY_SERVICE_ACCOUNT_JSON.strip():
        try:
            return json.loads(settings.GOOGLE_PLAY_SERVICE_ACCOUNT_JSON.strip())
        except Exception as exc:
            raise RuntimeError(f"Invalid GOOGLE_PLAY_SERVICE_ACCOUNT_JSON configuration: {exc}") from exc

    path = (settings.GOOGLE_PLAY_SERVICE_ACCOUNT_PATH or "").strip()
    if path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception as exc:
            raise RuntimeError(f"Failed to read Google Play service account file '{path}': {exc}") from exc

    raise RuntimeError(
        "Google Play service account credentials are not configured. "
        "Set GOOGLE_PLAY_SERVICE_ACCOUNT_JSON or GOOGLE_PLAY_SERVICE_ACCOUNT_PATH."
    )


async def _get_android_publisher_token() -> str:
    """Mint an OAuth2 access token for Google Play Android Publisher API."""
    info = _load_service_account_info()

    def _refresh() -> str:
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=[ANDROID_PUBLISHER_SCOPE]
        )
        creds.refresh(GoogleAuthRequest())
        return creds.token

    return await asyncio.to_thread(_refresh)


class PaymentService:
    @staticmethod
    async def fetch_google_play_subscription(
        package_name: str, purchase_token: str
    ) -> Dict[str, Any]:
        """Fetch authoritative subscription state from Google Play Developer API v3 (subscriptionsv2)."""
        access_token = await _get_android_publisher_token()
        url = (
            f"{ANDROID_PUBLISHER_BASE_URL}/applications/{package_name}"
            f"/purchases/subscriptionsv2/tokens/{purchase_token}"
        )
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.get(
                url, headers={"Authorization": f"Bearer {access_token}"}
            )

        if res.status_code in (400, 404, 410):
            raise ValueError("Invalid, expired, or unrecognized Google Play purchase token.")
        if res.status_code != 200:
            logger.error(
                f"Google Play subscriptionsv2 API error {res.status_code}: {res.text}"
            )
            raise RuntimeError("Failed to verify subscription with Google Play Store.")

        return res.json()

    @staticmethod
    async def acknowledge_google_play_subscription(
        package_name: str,
        subscription_id: str,
        purchase_token: str,
        developer_payload: str = "",
    ) -> None:
        """Acknowledge an unacknowledged Google Play subscription to prevent 3-day auto-refund."""
        access_token = await _get_android_publisher_token()
        url = (
            f"{ANDROID_PUBLISHER_BASE_URL}/applications/{package_name}"
            f"/purchases/subscriptions/{subscription_id}/tokens/{purchase_token}:acknowledge"
        )
        body = {"developerPayload": developer_payload} if developer_payload else {}
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.post(
                url,
                headers={"Authorization": f"Bearer {access_token}"},
                json=body,
            )
        if res.status_code not in (200, 204):
            logger.warning(
                f"Google Play acknowledge warning ({res.status_code}) for token={purchase_token[:12]}...: {res.text}"
            )

    @staticmethod
    def _extract_subscription_details(
        gp_data: Dict[str, Any],
        fallback_product_id: Optional[str],
        purchase_token: str,
    ) -> Dict[str, Any]:
        """Normalize Google Play subscriptionsv2 payload into billing fields."""
        sub_state = (gp_data.get("subscriptionState") or "").upper().strip()
        line_items = gp_data.get("lineItems") or []
        first_item = line_items[0] if isinstance(line_items, list) and line_items else {}

        raw_prod = first_item.get("productId") or fallback_product_id or "vip_monthly"
        offer_details = first_item.get("offerDetails") or {}
        base_plan_id = offer_details.get("basePlanId")
        effective_product_id = (
            f"{raw_prod}:{base_plan_id}"
            if base_plan_id and ":" not in str(raw_prod)
            else str(raw_prod)
        )

        expiry_time = parse_rfc3339_utc(first_item.get("expiryTime"))
        start_time = parse_rfc3339_utc(gp_data.get("startTime"))
        order_id = (
            first_item.get("latestSuccessfulOrderId")
            or gp_data.get("latestOrderId")
            or purchase_token
        )
        ext_ids = gp_data.get("externalAccountIdentifiers") or {}
        obfuscated_uid = ext_ids.get("obfuscatedExternalAccountId")
        linked_token = gp_data.get("linkedPurchaseToken")
        ack_state = (gp_data.get("acknowledgementState") or "").upper().strip()
        environment = "SANDBOX" if gp_data.get("testPurchase") is not None else "PRODUCTION"

        return {
            "subscription_state": sub_state,
            "raw_product_id": str(raw_prod),
            "effective_product_id": effective_product_id,
            "expiry_time": expiry_time,
            "start_time": start_time,
            "order_id": str(order_id),
            "obfuscated_uid": obfuscated_uid,
            "linked_token": linked_token,
            "acknowledgement_state": ack_state,
            "environment": environment,
        }

    @staticmethod
    async def verify_google_play_purchase(
        db: AsyncSession,
        user: User,
        request: GooglePlayVerifyRequest,
    ) -> PaymentTransaction:
        """Verify a Google Play purchase token directly with Google Play Developer API."""
        if not is_valid_vip_product(request.product_id):
            raise ValueError(f"Unknown or unsupported product ID: {request.product_id}")

        package_name = (request.package_name or settings.GOOGLE_PLAY_PACKAGE_NAME).strip()
        if package_name != settings.GOOGLE_PLAY_PACKAGE_NAME:
            raise ValueError("Invalid Android package name for purchase verification.")

        purchase_token = request.purchase_token.strip()
        if not purchase_token:
            raise ValueError("Purchase token is required.")

        # 1. Cross-account replay check on purchase_token before calling external API
        existing_token_tx = (
            await db.execute(
                select(PaymentTransaction)
                .where(PaymentTransaction.original_transaction_id == purchase_token)
                .order_by(PaymentTransaction.created_at.desc())
            )
        ).scalars().first()
        if existing_token_tx and existing_token_tx.user_id and existing_token_tx.user_id != user.id:
            raise ValueError("Purchase token belongs to another user account.")

        # 2. Fetch authoritative subscription state from Google Play
        gp_data = await PaymentService.fetch_google_play_subscription(
            package_name=package_name, purchase_token=purchase_token
        )
        details = PaymentService._extract_subscription_details(
            gp_data=gp_data,
            fallback_product_id=request.product_id,
            purchase_token=purchase_token,
        )

        if not (
            is_valid_vip_product(details["effective_product_id"])
            or is_valid_vip_product(details["raw_product_id"])
        ):
            raise ValueError(
                f"Unauthorized Google Play subscription product: {details['effective_product_id']}"
            )

        # 3. Verify external account binding if Play Billing passed obfuscatedExternalAccountId
        obfuscated_uid = details["obfuscated_uid"]
        if obfuscated_uid and str(obfuscated_uid).strip() != str(user.id):
            raise ValueError("Purchase belongs to another user account.")

        # 4. Cross-account replay check on order_id
        order_id = details["order_id"]
        existing_order_tx = (
            await db.execute(
                select(PaymentTransaction)
                .where(PaymentTransaction.transaction_id == order_id)
                .order_by(PaymentTransaction.created_at.desc())
            )
        ).scalars().first()
        if existing_order_tx and existing_order_tx.user_id and existing_order_tx.user_id != user.id:
            raise ValueError("Transaction belongs to another user account.")

        now_utc = datetime.now(timezone.utc)
        sub_state = details["subscription_state"]
        expiry_time = details["expiry_time"]
        is_unexpired = expiry_time is None or expiry_time > now_utc

        active_states = {"SUBSCRIPTION_STATE_ACTIVE", "SUBSCRIPTION_STATE_IN_GRACE_PERIOD"}
        is_canceled_active = sub_state == "SUBSCRIPTION_STATE_CANCELED" and is_unexpired

        if (sub_state in active_states and is_unexpired) or is_canceled_active:
            if details["acknowledgement_state"] == "ACKNOWLEDGEMENT_STATE_PENDING":
                await PaymentService.acknowledge_google_play_subscription(
                    package_name=package_name,
                    subscription_id=details["raw_product_id"],
                    purchase_token=purchase_token,
                    developer_payload=str(user.id),
                )

            event_type = "CANCELLATION" if is_canceled_active else "INITIAL_PURCHASE"
            tx_status = "CANCELED" if is_canceled_active else "ACTIVE"

            user.is_premium = True
            user.premium_until = expiry_time
            db.add(user)

            # Idempotent check for (order_id, event_type)
            dup = (
                await db.execute(
                    select(PaymentTransaction).where(
                        PaymentTransaction.transaction_id == order_id,
                        PaymentTransaction.event_type == event_type,
                    )
                )
            ).scalar_one_or_none()
            if dup:
                if dup.user_id is None:
                    dup.user_id = user.id
                await db.commit()
                await db.refresh(dup)
                await db.refresh(user)
                return dup

            tx = PaymentTransaction(
                user_id=user.id,
                provider="google_play",
                product_id=details["effective_product_id"],
                transaction_id=order_id,
                original_transaction_id=purchase_token,
                event_type=event_type,
                status=tx_status,
                expires_at=expiry_time,
                store="PLAY_STORE",
                environment=details["environment"],
                purchased_at=details["start_time"] or now_utc,
                raw_payload_json=json.dumps(gp_data, default=str),
            )
            db.add(tx)
            await db.commit()
            await db.refresh(tx)
            await db.refresh(user)
            logger.info(
                f"Verified Google Play purchase: user={user.id}, product={details['effective_product_id']}, state={sub_state}"
            )
            return tx

        # Inactive / expired / revoked subscription
        user.is_premium = False
        user.premium_until = None
        db.add(user)

        tx = PaymentTransaction(
            user_id=user.id,
            provider="google_play",
            product_id=details["effective_product_id"],
            transaction_id=order_id,
            original_transaction_id=purchase_token,
            event_type="EXPIRATION",
            status="EXPIRED",
            expires_at=expiry_time,
            store="PLAY_STORE",
            environment=details["environment"],
            purchased_at=details["start_time"] or now_utc,
            raw_payload_json=json.dumps(gp_data, default=str),
        )
        db.add(tx)
        await db.commit()
        await db.refresh(user)
        raise ValueError(f"Google Play subscription is not active (state: {sub_state or 'EXPIRED'}).")

    @staticmethod
    async def process_google_play_rtdn(
        db: AsyncSession, payload: GooglePlayRTDNPayload
    ) -> Optional[PaymentTransaction]:
        """Process Google Cloud Pub/Sub Real-Time Developer Notification (RTDN)."""
        raw_b64 = payload.message.data
        if not raw_b64:
            return None

        try:
            decoded_json = json.loads(base64.b64decode(raw_b64).decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid base64 Pub/Sub RTDN message payload: {exc}") from exc

        # Play Console test notification
        if "testNotification" in decoded_json:
            logger.info("Received Google Play RTDN testNotification.")
            return None

        sub_notif = decoded_json.get("subscriptionNotification")
        if not sub_notif:
            logger.info(f"Ignored non-subscription RTDN notification keys: {list(decoded_json.keys())}")
            return None

        notif_type_code = int(sub_notif.get("notificationType", 0))
        purchase_token = (sub_notif.get("purchaseToken") or "").strip()
        subscription_id = (sub_notif.get("subscriptionId") or "").strip()
        package_name = (decoded_json.get("packageName") or settings.GOOGLE_PLAY_PACKAGE_NAME).strip()

        if not purchase_token:
            raise ValueError("Missing purchaseToken in RTDN subscriptionNotification.")

        event_type = RTDN_NOTIFICATION_TYPE_MAP.get(notif_type_code, "RTDN_EVENT")

        # Query authoritative subscription state from Google Play Developer API
        gp_data = await PaymentService.fetch_google_play_subscription(
            package_name=package_name, purchase_token=purchase_token
        )
        details = PaymentService._extract_subscription_details(
            gp_data=gp_data,
            fallback_product_id=subscription_id,
            purchase_token=purchase_token,
        )

        order_id = details["order_id"]

        # 1. Idempotency check
        dup = (
            await db.execute(
                select(PaymentTransaction).where(
                    PaymentTransaction.transaction_id == order_id,
                    PaymentTransaction.event_type == event_type,
                )
            )
        ).scalar_one_or_none()
        if dup:
            logger.info(f"Duplicate Google Play RTDN ignored: order_id={order_id}, event={event_type}")
            return dup

        # 2. Resolve owning User via obfuscatedExternalAccountId or prior purchase_token
        user: Optional[User] = None
        if details["obfuscated_uid"]:
            try:
                user_uuid = uuid.UUID(str(details["obfuscated_uid"]))
                user = (
                    await db.execute(select(User).where(User.id == user_uuid))
                ).scalar_one_or_none()
            except ValueError:
                user = None

        if not user:
            tokens_to_check = [purchase_token]
            if details["linked_token"]:
                tokens_to_check.append(details["linked_token"])
            prior_tx = (
                await db.execute(
                    select(PaymentTransaction)
                    .where(
                        PaymentTransaction.original_transaction_id.in_(tokens_to_check),
                        PaymentTransaction.user_id.isnot(None),
                    )
                    .order_by(PaymentTransaction.created_at.desc())
                )
            ).scalars().first()
            if prior_tx and prior_tx.user_id:
                user = (
                    await db.execute(select(User).where(User.id == prior_tx.user_id))
                ).scalar_one_or_none()

        now_utc = datetime.now(timezone.utc)
        expiry_time = details["expiry_time"]
        sub_state = details["subscription_state"]
        is_valid_prod = (
            is_valid_vip_product(details["effective_product_id"])
            or is_valid_vip_product(details["raw_product_id"])
        )

        # 3. Apply authoritative VIP entitlement transition
        tx_status = "ACTIVE"
        if event_type == "REFUND":
            tx_status = "REFUNDED"
            if user:
                user.is_premium = False
                user.premium_until = None
                db.add(user)
        elif event_type in ("EXPIRATION", "BILLING_ISSUE") or sub_state in (
            "SUBSCRIPTION_STATE_EXPIRED",
            "SUBSCRIPTION_STATE_ON_HOLD",
            "SUBSCRIPTION_STATE_PAUSED",
            "SUBSCRIPTION_STATE_PENDING_PURCHASE_CANCELED",
        ):
            tx_status = "EXPIRED"
            if user:
                user.is_premium = False
                user.premium_until = None
                db.add(user)
        elif event_type == "CANCELLATION" or sub_state == "SUBSCRIPTION_STATE_CANCELED":
            tx_status = "CANCELED"
            if user:
                user.premium_until = expiry_time
                user.is_premium = bool(expiry_time and expiry_time > now_utc)
                db.add(user)
        elif event_type in ("INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION") and sub_state in (
            "SUBSCRIPTION_STATE_ACTIVE",
            "SUBSCRIPTION_STATE_IN_GRACE_PERIOD",
        ):
            tx_status = "ACTIVE"
            if user and is_valid_prod:
                user.is_premium = True
                user.premium_until = expiry_time
                db.add(user)

        tx = PaymentTransaction(
            user_id=user.id if user else None,
            provider="google_play",
            product_id=details["effective_product_id"],
            transaction_id=order_id,
            original_transaction_id=purchase_token,
            event_type=event_type,
            status=tx_status,
            expires_at=expiry_time,
            store="PLAY_STORE",
            environment=details["environment"],
            purchased_at=details["start_time"] or now_utc,
            raw_payload_json=json.dumps({"rtdn": decoded_json, "play_api": gp_data}, default=str),
        )
        db.add(tx)
        await db.commit()
        await db.refresh(tx)
        if user:
            await db.refresh(user)

        logger.info(
            f"Processed Google Play RTDN: type={event_type}, state={sub_state}, user_id={user.id if user else None}, status={tx_status}"
        )
        return tx

    @staticmethod
    async def sync_user_subscription(
        db: AsyncSession, user: User, request: DirectPaymentSyncRequest
    ) -> PaymentTransaction:
        """Reconcile client purchase: verifies with Google Play if purchase_token provided,
        or reconciles against existing server-verified PaymentTransaction records.
        NEVER grants VIP from client claims alone.
        """
        if not is_valid_vip_product(request.product_id):
            logger.warning(f"Sync attempt with unknown product ID: {request.product_id}")
            raise ValueError(f"Unknown or unsupported product ID: {request.product_id}")

        if request.purchase_token and request.purchase_token.strip():
            return await PaymentService.verify_google_play_purchase(
                db=db,
                user=user,
                request=GooglePlayVerifyRequest(
                    product_id=request.product_id,
                    purchase_token=request.purchase_token.strip(),
                    package_name=request.package_name,
                ),
            )

        if not request.transaction_id or not request.transaction_id.strip():
            raise ValueError("Either purchase_token or verified transaction_id is required.")

        tx_res = await db.execute(
            select(PaymentTransaction).where(
                PaymentTransaction.transaction_id == request.transaction_id.strip(),
            )
        )
        existing_tx = tx_res.scalar_one_or_none()

        if existing_tx:
            if existing_tx.status in ("EXPIRED", "REFUNDED", "CANCELED"):
                user.is_premium = False
                user.premium_until = None
                await db.commit()
                await db.refresh(user)
                raise ValueError(f"Transaction is inactive or has been {existing_tx.status.lower()}.")

            if existing_tx.user_id is None:
                existing_tx.user_id = user.id
            elif existing_tx.user_id != user.id:
                raise ValueError("Transaction belongs to another user account.")

            user.is_premium = True
            user.premium_until = existing_tx.expires_at
            await db.commit()
            await db.refresh(existing_tx)
            await db.refresh(user)
            return existing_tx

        raise ValueError(
            f"No verified purchase found for transaction ID '{request.transaction_id}'. "
            "Entitlement requires server-side purchase verification."
        )
