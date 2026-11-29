import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_current_auth_context, get_db
from app.core.config import settings
from app.models.payment import PaymentTransaction
from app.schemas.payment import (
    DirectPaymentSyncRequest,
    GooglePlayRTDNPayload,
    GooglePlayVerifyRequest,
    SubscriptionStatusResponse,
)
from app.services.payment_service import PaymentService

router = APIRouter()
logger = logging.getLogger(__name__)


def _verify_rtdn_request(
    authorization: Optional[str], token: Optional[str]
) -> None:
    """Authenticate incoming Google Cloud Pub/Sub RTDN push requests."""
    configured_secret = (settings.GOOGLE_PLAY_RTDN_TOKEN or "").strip()
    configured_audience = (settings.GOOGLE_PLAY_RTDN_AUDIENCE or "").strip()

    if not configured_secret and not configured_audience:
        if (settings.ENVIRONMENT or "").strip().lower() in ["production", "prod"]:
            logger.error(
                "Google Play RTDN webhook rejected: neither GOOGLE_PLAY_RTDN_TOKEN nor GOOGLE_PLAY_RTDN_AUDIENCE is configured."
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Payment webhook authentication is not configured.",
            )
        return

    if configured_secret:
        raw_auth = (authorization or "").strip()
        raw_query_tok = (token or "").strip()
        valid_headers = {configured_secret, f"Bearer {configured_secret}"}
        if raw_auth in valid_headers or raw_query_tok == configured_secret:
            return
        if not configured_audience:
            logger.warning("Unauthorized Google Play RTDN webhook attempt.")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing RTDN webhook authorization token.",
            )

    if configured_audience:
        raw_auth = (authorization or "").strip()
        if not raw_auth.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing Pub/Sub OIDC Bearer token.",
            )
        bearer_jwt = raw_auth[7:].strip()
        try:
            from google.auth.transport import requests as google_requests
            from google.oauth2 import id_token as google_id_token

            google_id_token.verify_oauth2_token(
                bearer_jwt, google_requests.Request(), audience=configured_audience
            )
            return
        except Exception as exc:
            logger.warning(f"Invalid Google Cloud Pub/Sub OIDC token: {exc}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Pub/Sub OIDC authentication token.",
            )


@router.post("/google-play/verify", response_model=SubscriptionStatusResponse)
async def verify_google_play_purchase(
    request: GooglePlayVerifyRequest,
    auth_context: AuthContext = Depends(get_current_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionStatusResponse:
    """Verify a Google Play Billing subscription purchase token server-side and grant VIP."""
    if auth_context.is_guest or not auth_context.user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guest accounts must register before subscribing to VIP Premium.",
            headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
        )

    try:
        tx = await PaymentService.verify_google_play_purchase(
            db=db, user=auth_context.user, request=request
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )

    return SubscriptionStatusResponse(
        is_premium=auth_context.user.is_premium,
        role_tier="premium" if auth_context.user.is_premium else "regular",
        premium_until=auth_context.user.premium_until,
        active_product_id=tx.product_id if tx else request.product_id,
        status="ACTIVE" if auth_context.user.is_premium else "EXPIRED",
    )


@router.post("/google-play/rtdn", status_code=status.HTTP_200_OK)
async def google_play_rtdn_webhook(
    payload: GooglePlayRTDNPayload,
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Receive Google Cloud Pub/Sub Real-Time Developer Notifications (RTDN) from Play Store."""
    _verify_rtdn_request(authorization=authorization, token=token)

    try:
        tx = await PaymentService.process_google_play_rtdn(db=db, payload=payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )

    return {
        "status": "success",
        "event_type": tx.event_type if tx else "TEST_OR_IGNORED",
        "transaction_id": str(tx.id) if tx else None,
    }


@router.post("/sync", response_model=SubscriptionStatusResponse)
async def sync_subscription(
    request: DirectPaymentSyncRequest,
    auth_context: AuthContext = Depends(get_current_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionStatusResponse:
    """Reconcile a verified subscription or verify a Google Play purchase_token."""
    if auth_context.is_guest or not auth_context.user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guest accounts must register before subscribing to VIP Premium.",
            headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
        )

    try:
        tx = await PaymentService.sync_user_subscription(db, auth_context.user, request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )

    sub_status = "ACTIVE" if auth_context.user.is_premium else ("PENDING_VERIFICATION" if tx is None else "EXPIRED")

    return SubscriptionStatusResponse(
        is_premium=auth_context.user.is_premium,
        role_tier="premium" if auth_context.user.is_premium else "regular",
        premium_until=auth_context.user.premium_until,
        active_product_id=tx.product_id if tx else request.product_id,
        status=sub_status,
    )


@router.get("/subscription-status", response_model=SubscriptionStatusResponse)
async def get_subscription_status(
    auth_context: AuthContext = Depends(get_current_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionStatusResponse:
    """Query current user subscription status, VIP tier, and expiration timestamp."""
    if auth_context.is_guest or not auth_context.user:
        return SubscriptionStatusResponse(
            is_premium=False,
            role_tier="guest",
            premium_until=None,
            active_product_id=None,
            status="GUEST",
        )

    user = auth_context.user
    active_product = None
    if user.is_premium:
        latest_tx = (
            await db.execute(
                select(PaymentTransaction.product_id)
                .where(PaymentTransaction.user_id == user.id)
                .order_by(PaymentTransaction.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        active_product = latest_tx or "vip_monthly"

    return SubscriptionStatusResponse(
        is_premium=user.is_premium,
        role_tier=auth_context.role_tier,
        premium_until=user.premium_until,
        active_product_id=active_product,
        status="ACTIVE" if user.is_premium else "EXPIRED",
    )
