from typing import Any, Dict, List
from pydantic import BaseModel


class ModelUsageBreakdown(BaseModel):
    model_name: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float


class AnalyticsResponse(BaseModel):
    total_users: int
    active_users: int
    verified_users: int
    total_conversations: int
    total_messages: int
    total_tokens_used: int
    estimated_ai_cost_usd: float
    pending_reports_count: int
    model_breakdown: List[ModelUsageBreakdown] = []

class GuestFunnelMetrics(BaseModel):
    guests_today: int = 0
    guests_7d: int = 0
    guests_30d: int = 0
    total_guests: int = 0
    total_conversions: int = 0
    conversion_rate_pct: float = 0.0
    total_guest_ai_replies: int = 0
    funnel_sessions_created: int = 0
    funnel_chat_started: int = 0
    funnel_gate_shown: int = 0
    funnel_converted: int = 0
