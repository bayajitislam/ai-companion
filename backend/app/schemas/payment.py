from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class RevenueCatEvent(BaseModel):
    id: Optional[str] = None
    type: str = Field(..., description="RevenueCat Event Type (INITIAL_PURCHASE, RENEWAL, EXPIRATION, CANCELLATION, REFUND, etc.)")
    app_user_id: Optional[str] = None
    product_id: Optional[str] = None
    transaction_id: Optional[str] = None
    original_transaction_id: Optional[str] = None
    expiration_at_ms: Optional[int] = None
    purchased_at_ms: Optional[int] = None
    environment: Optional[str] = "PRODUCTION"


class RevenueCatWebhookPayload(BaseModel):
    api_version: Optional[str] = None
    event: RevenueCatEvent


class DirectPaymentSyncRequest(BaseModel):
    product_id: str
    transaction_id: str
    expires_at_ms: Optional[int] = None


class SubscriptionStatusResponse(BaseModel):
    is_premium: bool
    role_tier: str
    premium_until: Optional[datetime] = None
    active_product_id: Optional[str] = None
    status: str
