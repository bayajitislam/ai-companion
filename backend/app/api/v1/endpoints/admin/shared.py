"""Shared helpers, Pydantic request/response models, and secret masking utilities
used across all admin sub-routers.
"""
import uuid
from typing import Any, Optional, List
from pydantic import BaseModel, field_validator

from app.models.config import AppConfig
from app.schemas.config import AppConfigResponse

SECRET_MASK = "••••••••••••"
SECRET_FIELDS = {
    "gemini_api_key",
    "openai_api_key",
    "deepseek_api_key",
    "openrouter_api_key",
    "smtp_password",
    "cloudinary_api_secret",
}


def mask_secret(val: Optional[str]) -> Optional[str]:
    if val and val.strip():
        return SECRET_MASK
    return None


def build_masked_config_response(config: AppConfig) -> AppConfigResponse:
    """Build a masked AppConfigResponse from the database-backed AppConfig row.

    SECURITY: Secrets are sourced directly from ``settings`` (pydantic-settings,
    which already reads .env at startup with correct precedence).  The previous
    ``dotenv_values(".env")`` direct filesystem read was CWD-fragile and
    redundant — removed as part of Task 11 security hardening.
    """
    from app.core.config import settings

    return AppConfigResponse(
        id=config.id,
        admob_enabled=config.admob_enabled,
        ad_banner_unit_id=config.ad_banner_unit_id,
        ad_interstitial_unit_id=config.ad_interstitial_unit_id,
        ad_rewarded_unit_id=config.ad_rewarded_unit_id,
        max_daily_free_messages=config.max_daily_free_messages,
        guest_experience_enabled=config.guest_experience_enabled,
        guest_ai_replies_limit=config.guest_ai_replies_limit,
        guest_avatar_url=config.guest_avatar_url,
        interstitial_ad_frequency=config.interstitial_ad_frequency,
        rewarded_ad_bonus_messages=config.rewarded_ad_bonus_messages,
        rewarded_ads_enabled=config.rewarded_ads_enabled,
        vip_limits_enabled=config.vip_limits_enabled,
        vip_daily_ai_limit=config.vip_daily_ai_limit,
        maintenance_mode=config.maintenance_mode,
        daily_streak_banner_enabled=config.daily_streak_banner_enabled,
        ai_generation_enabled=config.ai_generation_enabled,
        ai_system_prompt_preamble=config.ai_system_prompt_preamble,
        global_daily_ai_limit=config.global_daily_ai_limit,
        # Provider API keys — mask via settings (never raw)
        gemini_api_key=mask_secret(settings.GEMINI_API_KEY),
        openai_api_key=mask_secret(settings.OPENAI_API_KEY),
        deepseek_api_key=mask_secret(settings.DEEPSEEK_API_KEY),
        openrouter_api_key=mask_secret(settings.OPENROUTER_API_KEY),
        # Cloudinary — public fields pass through; secret masked
        cloudinary_cloud_name=settings.CLOUDINARY_CLOUD_NAME or None,
        cloudinary_api_key=settings.CLOUDINARY_API_KEY or None,
        cloudinary_api_secret=mask_secret(settings.CLOUDINARY_API_SECRET),
        # Google OAuth — public client ID passes through (not a secret)
        google_client_id=(config.google_client_id and config.google_client_id.strip()) or settings.GOOGLE_CLIENT_ID or None,
        # SMTP — host/port/user are safe metadata; password masked
        smtp_host=settings.SMTP_HOST or None,
        smtp_port=settings.SMTP_PORT or None,
        smtp_user=settings.SMTP_USER or None,
        smtp_password=mask_secret(settings.SMTP_PASSWORD),
        # App Version & Release Enforcement (from DB)
        min_supported_version=config.min_supported_version,
        latest_version=config.latest_version,
        force_update_message=config.force_update_message,
        play_store_url=config.play_store_url,
        # Model routing — from DB (admin-configurable)
        free_user_provider=config.free_user_provider,
        free_user_model=config.free_user_model,
        free_ai_key_id=config.free_ai_key_id,
        vip_user_provider=config.vip_user_provider,
        vip_user_model=config.vip_user_model,
        vip_ai_key_id=config.vip_ai_key_id,
        # Home & Banner Controls
        home_featured_characters_enabled=config.home_featured_characters_enabled,
        home_recommendations_enabled=config.home_recommendations_enabled,
        home_exploration_pct=config.home_exploration_pct,
        home_recently_shown_cooldown_hours=config.home_recently_shown_cooldown_hours,
        promotional_banners_enabled=config.promotional_banners_enabled,
        banner_placement_frequency=config.banner_placement_frequency,
        updated_at=config.updated_at,
    )


# ── Request / Response Pydantic models ────────────────────────────────────────

class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminUserPremiumUpdate(BaseModel):
    is_premium: bool


class AdminUserSuperuserUpdate(BaseModel):
    is_superuser: bool


class AdminUserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str | None = None
    is_active: bool
    is_superuser: bool
    is_verified: bool
    is_premium: bool = False
    premium_until: Any = None
    last_active_date: Any = None
    # Task 11 Fix 3: raw google_id (OAuth sub-claim PII) replaced with safe boolean.
    # Admin UI only needs to know whether Google SSO is linked, not the raw identifier.
    has_google_account: bool = False
    has_fcm_token: bool = False
    push_notifications_enabled: bool = True
    total_tokens_used: int = 0
    total_conversations: int = 0
    created_at: Any



class AdminCharacterResponse(BaseModel):
    id: uuid.UUID
    name: str
    title: str
    tagline: str | None = None
    description: str | None = None
    system_prompt: str
    greeting: str | None = None
    avatar_url: str | None = None
    banner_url: str | None = None
    personality_tags: List[str] | None = None
    relationship_status: str | None = None
    category: str = "General"
    is_public: bool
    access_level: str = "FREE"
    is_featured: bool = False
    is_active: bool = True
    approval_status: str = "approved"
    rejection_reason: str | None = None
    is_deleted: bool = False
    total_time_spent_seconds: int = 0
    creator_id: uuid.UUID | None = None
    creator_email: str | None = None
    created_at: Any

    @field_validator("personality_tags", mode="before")
    @classmethod
    def parse_personality_tags(cls, v):
        if isinstance(v, str):
            if not v.strip():
                return []
            try:
                import json
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [str(x) for x in parsed]
            except Exception:
                return [x.strip() for x in v.split(",") if x.strip()]
        return v


class AdminPopularCharacterResponse(BaseModel):
    id: uuid.UUID
    name: str
    title: str
    avatar_url: str | None = None
    category: str = "General"
    is_public: bool
    approval_status: str = "approved"
    is_deleted: bool = False
    creator_email: str | None = None
    total_conversations: int = 0
    total_messages: int = 0
    total_favorites: int = 0
    total_time_spent_seconds: int = 0
    created_at: Any

