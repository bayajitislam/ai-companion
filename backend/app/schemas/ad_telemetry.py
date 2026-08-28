from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field


class AdTelemetryEventCreate(BaseModel):
    """Payload sent by clients to record an ad lifecycle or impression event."""
    ad_type: str = Field(..., description="Ad format: REWARDED, INTERSTITIAL, BANNER")
    event_type: str = Field(..., description="Action: IMPRESSION, COMPLETED, FAILED_TO_LOAD, FAILED_TO_SHOW, REWARD_CLAIMED")
    placement: Optional[str] = Field(None, description="Trigger context: chat_open, chat_interval, after_creation, transition, manual_reward")
    ad_unit_id: Optional[str] = Field(None, description="AdMob ad unit identifier")
    country_code: Optional[str] = Field(None, description="ISO-2 country code fallback from client")
    error_code: Optional[str] = Field(None, description="AdMob error code if failed")
    error_message: Optional[str] = Field(None, description="AdMob error diagnostics")
    metadata_json: Optional[Dict[str, Any]] = Field(None, description="Additional contextual JSON metadata")


class AdTelemetryBatchCreate(BaseModel):
    """Batch payload for uploading multiple telemetry events at once."""
    events: List[AdTelemetryEventCreate] = Field(..., min_length=1, max_length=50)


class AdminAdSummaryResponse(BaseModel):
    """High-level AdMob performance, monetization funnel, and error metrics."""
    total_impressions: int = 0
    interstitial_impressions: int = 0
    rewarded_impressions: int = 0
    banner_impressions: int = 0

    rewarded_completed_count: int = 0
    rewards_claimed_count: int = 0
    reward_completion_rate_pct: float = 0.0
    reward_claim_rate_pct: float = 0.0

    total_bonus_messages_granted: int = 0

    unique_viewers_total: int = 0
    unique_viewers_free: int = 0
    unique_viewers_guest: int = 0
    unique_viewers_vip: int = 0

    load_failure_count: int = 0
    show_failure_count: int = 0


class AdminAdTrendPoint(BaseModel):
    """Aggregated ad activity data point for a single time bucket."""
    date_label: str
    timestamp: datetime
    total_impressions: int = 0
    interstitial_impressions: int = 0
    rewarded_impressions: int = 0
    rewarded_completed: int = 0
    rewards_claimed: int = 0
    bonus_messages: int = 0
    unique_viewers: int = 0


class AdminAdTrendsResponse(BaseModel):
    """Time-series trend response across 7d, 30d, 12m, or 5y."""
    range: str
    points: List[AdminAdTrendPoint] = []


class AdminAdCountryBreakdown(BaseModel):
    """Aggregated ad activity for a specific country."""
    country_code: str
    country_name: str
    impressions: int = 0
    rewarded: int = 0
    interstitial: int = 0
    unique_users: int = 0
    percentage: float = 0.0


class AdminAdCountryResponse(BaseModel):
    """Country breakdown response."""
    total_impressions: int = 0
    countries: List[AdminAdCountryBreakdown] = []


class AdminAdTierMetric(BaseModel):
    """Metric for a specific user segment tier."""
    tier: str
    impressions: int = 0
    unique_users: int = 0
    percentage: float = 0.0


class AdminAdPlacementMetric(BaseModel):
    """Metric for a specific ad placement."""
    placement: str
    impressions: int = 0
    unique_users: int = 0
    percentage: float = 0.0


class AdminAdBreakdownResponse(BaseModel):
    """Breakdown across user tiers and UI placement locations."""
    by_tier: List[AdminAdTierMetric] = []
    by_placement: List[AdminAdPlacementMetric] = []
