from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class ModelUsageBreakdown(BaseModel):
    model_name: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float


class AnalyticsResponse(BaseModel):
    total_users: int
    active_users: int  # Behavioral active users (last 30d activity)
    non_banned_users: int = 0  # Total accounts with is_active == True
    dau: int = 0  # Daily Active Users (sent msg or logged in last 24h)
    wau: int = 0  # Weekly Active Users (active in last 7 days)
    mau: int = 0  # Monthly Active Users (active in last 30 days)
    verified_users: int
    total_conversations: int
    total_messages: int
    total_tokens_used: int
    estimated_ai_cost_usd: float
    pending_reports_count: int
    model_breakdown: List[ModelUsageBreakdown] = []
    total_error_logs: int = 0
    ai_quota_errors: int = 0
    smtp_errors: int = 0
    recent_errors: List[Dict[str, Any]] = []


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
    new_users: int = 0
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
    avatar_url: Optional[str] = None
    category: str = "General"
    is_featured: bool = False
    message_count: int = 0
    unique_users: int = 0
    percentage: float = 0.0


# ==============================================================================
# AI Analytics Schemas
# ==============================================================================

class AIProviderBreakdownItem(BaseModel):
    provider: str
    generations: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    percentage: float = 0.0


class AIModelBreakdownItem(BaseModel):
    model_name: str
    provider: Optional[str] = None
    generations: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    percentage: float = 0.0


class AITierBreakdownItem(BaseModel):
    tier: str  # VIP, FREE, GUEST
    generations: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    avg_cost_per_generation_usd: float = 0.0


class AITopUserItem(BaseModel):
    user_id: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    is_premium: bool = False
    generations: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    avg_cost_per_generation_usd: float = 0.0


class AITrendPoint(BaseModel):
    date_label: str
    timestamp: str
    generations: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    failed_generations: int = 0


class AdminAIAnalyticsResponse(BaseModel):
    range: str
    total_generations: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    avg_cost_per_generation_usd: float = 0.0
    failed_generations_count: int = 0
    provider_breakdown: List[AIProviderBreakdownItem] = []
    model_breakdown: List[AIModelBreakdownItem] = []
    tier_breakdown: List[AITierBreakdownItem] = []
    top_users: List[AITopUserItem] = []
    trends: List[AITrendPoint] = []


# ==============================================================================
# Guest Funnel Schemas
# ==============================================================================

class GuestFunnelStageItem(BaseModel):
    stage_key: str
    stage_name: str
    count: int = 0
    conversion_from_previous_pct: float = 0.0
    conversion_from_start_pct: float = 0.0
    drop_off_count: int = 0


class GuestFunnelTrendPoint(BaseModel):
    date_label: str
    timestamp: str
    sessions_created: int = 0
    chats_started: int = 0
    gates_shown: int = 0
    signups: int = 0
    returning_logins: int = 0
    vip_conversions: int = 0
    conversion_rate_pct: float = 0.0


class AdminGuestFunnelResponse(BaseModel):
    range: str = "7d"
    total_guest_sessions: int = 0
    total_chats_started: int = 0
    total_gates_shown: int = 0
    total_signups: int = 0
    total_returning_logins: int = 0
    total_active_users: int = 0
    total_vip_conversions: int = 0
    overall_conversion_rate_pct: float = 0.0
    # Legacy backwards compatibility
    total_guests: int = 0
    total_conversions: int = 0
    conversion_rate_pct: float = 0.0
    guests_today: int = 0
    guests_7d: int = 0
    guests_30d: int = 0
    total_guest_ai_replies: int = 0
    funnel_sessions_created: int = 0
    funnel_chat_started: int = 0
    funnel_gate_shown: int = 0
    funnel_converted: int = 0
    stages: List[GuestFunnelStageItem] = []
    trends: List[GuestFunnelTrendPoint] = []


# ==============================================================================
# Character Analytics Schemas
# ==============================================================================

class CharacterAnalyticsItem(BaseModel):
    character_id: str
    name: str
    avatar_url: Optional[str] = None
    category: str = "General"
    is_featured: bool = False
    is_active: bool = True
    conversations_count: int = 0
    messages_count: int = 0
    registered_messages: int = 0
    guest_messages: int = 0
    unique_users: int = 0
    favorites_count: int = 0
    popularity_rank: int = 0
    popularity_score: float = 0.0


class AdminCharacterAnalyticsResponse(BaseModel):
    total_characters: int = 0
    total_messages: int = 0
    total_conversations: int = 0
    total_favorites: int = 0
    characters: List[CharacterAnalyticsItem] = []
