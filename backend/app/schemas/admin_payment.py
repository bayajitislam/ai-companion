"""Admin Payment & Revenue schemas for Lashara Admin V2."""
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, Field


class AdminPaymentTransactionResponse(BaseModel):
    id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    user_email: Optional[str] = None
    user_full_name: Optional[str] = None
    provider: str
    product_id: Optional[str] = None
    transaction_id: Optional[str] = None
    original_transaction_id: Optional[str] = None
    event_type: str
    status: str
    amount_usd: Optional[float] = None
    currency: Optional[str] = None
    store: Optional[str] = None
    environment: Optional[str] = None
    expires_at: Optional[datetime] = None
    purchased_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class AdminPaymentListResponse(BaseModel):
    total: int
    page: int
    limit: int
    gross_revenue_usd: float = 0.0
    refund_volume_usd: float = 0.0
    net_revenue_usd: float = 0.0
    items: List[AdminPaymentTransactionResponse] = []


class AdminPaymentSummaryResponse(BaseModel):
    gross_revenue_usd: float = 0.0
    refunds_usd: float = 0.0
    net_revenue_usd: float = 0.0
    total_transactions: int = 0
    successful_transactions: int = 0
    refund_count: int = 0
    active_vip_count: int = 0
    monthly_subscriptions_count: int = 0
    yearly_subscriptions_count: int = 0
    records_with_amount_count: int = 0
    records_missing_amount_count: int = 0


class AdminRevenueTrendPoint(BaseModel):
    date_label: str
    timestamp: datetime
    gross_revenue_usd: float = 0.0
    refunds_usd: float = 0.0
    net_revenue_usd: float = 0.0
    transaction_count: int = 0
    new_vip_count: int = 0
    cancelled_vip_count: int = 0


class AdminRevenueTrendsResponse(BaseModel):
    range: str
    environment: str = "PRODUCTION"
    points: List[AdminRevenueTrendPoint] = []
