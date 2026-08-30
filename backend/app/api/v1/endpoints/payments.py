import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_current_auth_context, get_db
from app.core.config import settings
from app.schemas.payment import (
    DirectPaymentSyncRequest,
    RevenueCatWebhookPayload,
    SubscriptionStatusResponse,
)
from app.services.payment_service import PaymentService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/revenuecat/webhook", status_code=status.HTTP_200_OK)
async def revenuecat_webhook(
    payload: RevenueCatWebhookPayload,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Public RevenueCat Webhook receiver endpoint.
    
    Processes real-time events (INITIAL_PURCHASE, RENEWAL, CANCELLATION, EXPIRATION, REFUND)
    and automatically updates user premium status and subscription logs.
    """
    # Verify Authorization secret if configured
    if settings.REVENUECAT_WEBHOOK_SECRET:
        raw_auth = (authorization or "").strip()
        secret = settings.REVENUECAT_WEBHOOK_SECRET.strip()
        valid_auth_headers = {secret, f"Bearer {secret}"}
        if raw_auth not in valid_auth_headers:
            logger.warning("Unauthorized RevenueCat webhook attempt with invalid auth header.")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing webhook authorization secret.",
            )

    transaction = await PaymentService.process_revenuecat_webhook(db, payload)
    return {
        "status": "success",
        "event_type": payload.event.type,
        "transaction_id": str(transaction.id) if transaction else None,
    }


@router.post("/sync", response_model=SubscriptionStatusResponse)
async def sync_subscription(
    request: DirectPaymentSyncRequest,
    auth_context: AuthContext = Depends(get_current_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionStatusResponse:
    """Direct purchase sync endpoint called by client app upon completing an IAP purchase."""
    if auth_context.is_guest or not auth_context.user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Guest accounts must register before subscribing to VIP Premium.",
            headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
        )

    try:
        tx = await PaymentService.sync_user_subscription(db, auth_context.user, request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    sub_status = "ACTIVE" if auth_context.user.is_premium else ("PENDING_VERIFICATION" if tx is None else "EXPIRED")

    return SubscriptionStatusResponse(
        is_premium=auth_context.user.is_premium,
        role_tier="premium" if auth_context.user.is_premium else "regular",
        premium_until=auth_context.user.premium_until,
        active_product_id=request.product_id,
        status=sub_status,
    )



@router.get("/subscription-status", response_model=SubscriptionStatusResponse)
async def get_subscription_status(
    auth_context: AuthContext = Depends(get_current_auth_context),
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
    role_tier = auth_context.role_tier

    return SubscriptionStatusResponse(
        is_premium=user.is_premium,
        role_tier=role_tier,
        premium_until=user.premium_until,
        active_product_id="vip_subscription" if user.is_premium else None,
        status="ACTIVE" if user.is_premium else "EXPIRED",
    )
