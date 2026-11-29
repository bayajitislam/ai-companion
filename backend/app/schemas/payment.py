from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class GooglePlayVerifyRequest(BaseModel):
    """Client purchase verification request sent after Google Play Billing completes."""
    product_id: str = Field(..., min_length=1, description="Google Play subscription SKU or product_id:base_plan_id")
    purchase_token: str = Field(..., min_length=1, description="Google Play purchase token returned by BillingClient")
    package_name: Optional[str] = Field(None, description="Optional Android package name (validated against server config)")


class PubSubMessage(BaseModel):
    data: Optional[str] = None
    messageId: Optional[str] = None
    publishTime: Optional[str] = None
    attributes: Optional[Dict[str, Any]] = None


class GooglePlayRTDNPayload(BaseModel):
    """Google Cloud Pub/Sub push payload wrapping Play Real-Time Developer Notifications."""
    message: PubSubMessage
    subscription: Optional[str] = None


class DirectPaymentSyncRequest(BaseModel):
    """Reconciliation / sync request supporting direct purchase_token or existing transaction_id."""
    product_id: str
    transaction_id: Optional[str] = None
    purchase_token: Optional[str] = None
    package_name: Optional[str] = None
    expires_at_ms: Optional[int] = None


class SubscriptionStatusResponse(BaseModel):
    is_premium: bool
    role_tier: str
    premium_until: Optional[datetime] = None
    active_product_id: Optional[str] = None
    status: str
