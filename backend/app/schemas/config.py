from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class AppConfigBase(BaseModel):
    id: int
    admob_enabled: bool = True
    ad_banner_unit_id: str = ""
    ad_interstitial_unit_id: str = ""
    ad_rewarded_unit_id: str = ""
    max_daily_free_messages: int = 50
    rewarded_ad_bonus_messages: int = 5
    rewarded_ads_enabled: bool = True
    vip_limits_enabled: bool = True
    vip_daily_ai_limit: int = 500
    maintenance_mode: bool = False
    daily_streak_banner_enabled: bool = True
    guest_experience_enabled: bool = True
    guest_ai_replies_limit: int = 1
    guest_avatar_url: Optional[str] = None
    interstitial_ad_frequency: int = 10
    ai_generation_enabled: bool = True
    ai_system_prompt_preamble: Optional[str] = None

    # App Release Version Control (Soft & Hard Updates)
    min_supported_version: str = "1.0.0"
    latest_version: str = "1.0.0"
    force_update_message: Optional[str] = "A critical update is required to continue using the application."
    play_store_url: Optional[str] = "https://play.google.com/store/apps/details?id=com.lashara.ai"

    # Google Auth Public Settings
    google_client_id: Optional[str] = None

    # Model Routing & Dynamic Keys
    free_user_provider: str = "gemini"
    free_user_model: str = "gemini-3.1-flash-lite"
    free_ai_key_id: Optional[int] = None
    vip_user_provider: str = "gemini"
    vip_user_model: str = "gemini-3.1-flash-lite"
    vip_ai_key_id: Optional[int] = None

    # Home Recommendation & Feature Controls
    home_featured_characters_enabled: bool = True
    home_recommendations_enabled: bool = True
    home_exploration_pct: int = 20
    home_recently_shown_cooldown_hours: int = 24

    # Promotional Banner Controls
    promotional_banners_enabled: bool = True
    banner_placement_frequency: int = 4

    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PublicAppConfigResponse(AppConfigBase):
    """Publicly safe config parameters returned to mobile and client applications."""
    pass


class AppConfigResponse(AppConfigBase):
    """Full admin configuration response including global thresholds and provider vault status."""
    global_daily_ai_limit: int = 10000

    # Provider Vault & API Key Status
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None

    # Cloud CDN Credentials
    cloudinary_cloud_name: Optional[str] = None
    cloudinary_api_key: Optional[str] = None
    cloudinary_api_secret: Optional[str] = None

    # Email SMTP Credentials
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from_email: Optional[str] = None


class AppConfigUpdate(BaseModel):
    """Schema for partial administrative updates to application operational settings.

    SECURITY: Credential and secret fields (API keys, SMTP passwords, cloud secrets) are
    intentionally excluded from this schema. Environment-level secrets must be managed
    via server-side .env / deployment configuration and cannot be changed through the Admin API.
    Extra fields are forbidden (HTTP 422) to prevent accidental credential submission.
    """
    model_config = ConfigDict(extra="forbid")

    admob_enabled: Optional[bool] = None
    ad_banner_unit_id: Optional[str] = None
    ad_interstitial_unit_id: Optional[str] = None
    ad_rewarded_unit_id: Optional[str] = None
    max_daily_free_messages: Optional[int] = Field(None, ge=0)
    guest_experience_enabled: Optional[bool] = None
    guest_ai_replies_limit: Optional[int] = Field(None, ge=0)
    guest_avatar_url: Optional[str] = None
    interstitial_ad_frequency: Optional[int] = Field(None, ge=1)
    rewarded_ad_bonus_messages: Optional[int] = Field(None, ge=0)
    rewarded_ads_enabled: Optional[bool] = None
    vip_limits_enabled: Optional[bool] = None
    vip_daily_ai_limit: Optional[int] = Field(None, ge=0)
    maintenance_mode: Optional[bool] = None
    daily_streak_banner_enabled: Optional[bool] = None
    ai_generation_enabled: Optional[bool] = None
    ai_system_prompt_preamble: Optional[str] = None
    global_daily_ai_limit: Optional[int] = Field(None, ge=1)

    min_supported_version: Optional[str] = None
    latest_version: Optional[str] = None
    force_update_message: Optional[str] = None
    play_store_url: Optional[str] = None

    google_client_id: Optional[str] = None

    free_user_provider: Optional[str] = None
    free_user_model: Optional[str] = None
    free_ai_key_id: Optional[int] = None
    vip_user_provider: Optional[str] = None
    vip_user_model: Optional[str] = None
    vip_ai_key_id: Optional[int] = None


class MonetizationAdEligibilityResponse(BaseModel):
    admob_enabled: bool = False
    banner_unit_id: str = ""
    interstitial_unit_id: str = ""
    rewarded_unit_id: str = ""
    interstitial_frequency: int = 10
    user_is_vip: bool = False


class EnvStatusItem(BaseModel):
    key: str
    name: str
    category: str
    is_configured: bool
    description: str
    details: Optional[str] = None


class EnvStatusResponse(BaseModel):
    items: List[EnvStatusItem]
