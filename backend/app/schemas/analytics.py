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


class TrendPoint(BaseModel):
    date_label: str
    total_users: int = 0
    premium_users: int = 0
    free_users: int = 0
    guest_sessions: int = 0
    conversions: int = 0
    tokens_used: int = 0
    ai_cost_usd: float = 0.0


class AnalyticsTrendsResponse(BaseModel):
    range: str
    points: List[TrendPoint] = []


class CharacterDistributionPoint(BaseModel):
    character_id: str
    character_name: str
    message_count: int = 0
    percentage: float = 0.0

