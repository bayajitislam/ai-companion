"""Shared helpers, Pydantic request/response models, and secret masking utilities
used across all admin sub-routers.
"""
import uuid
from typing import Any, Optional
from pydantic import BaseModel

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
    from app.core.config import settings

    effective_gemini = config.gemini_api_key or settings.GEMINI_API_KEY
    effective_openai = config.openai_api_key or getattr(settings, "OPENAI_API_KEY", "")
    effective_deepseek = config.deepseek_api_key or getattr(settings, "DEEPSEEK_API_KEY", "")
    effective_openrouter = config.openrouter_api_key or getattr(settings, "OPENROUTER_API_KEY", "")

    effective_smtp_pass = config.smtp_password or settings.SMTP_PASSWORD
    effective_google = config.google_client_id or settings.GOOGLE_CLIENT_ID
    effective_cloud_name = config.cloudinary_cloud_name or getattr(settings, "CLOUDINARY_CLOUD_NAME", "")
    effective_cdn_key = config.cloudinary_api_key or getattr(settings, "CLOUDINARY_API_KEY", "")
    effective_cdn_secret = config.cloudinary_api_secret or getattr(settings, "CLOUDINARY_API_SECRET", "")

    return AppConfigResponse(
        id=config.id,
        admob_enabled=config.admob_enabled,
        ad_banner_unit_id=config.ad_banner_unit_id,
        ad_interstitial_unit_id=config.ad_interstitial_unit_id,
        ad_rewarded_unit_id=config.ad_rewarded_unit_id,
        max_daily_free_messages=config.max_daily_free_messages,
        maintenance_mode=config.maintenance_mode,
        ai_generation_enabled=config.ai_generation_enabled,
        global_daily_ai_limit=config.global_daily_ai_limit,
        gemini_api_key=mask_secret(effective_gemini),
        openai_api_key=mask_secret(effective_openai),
        deepseek_api_key=mask_secret(effective_deepseek),
        openrouter_api_key=mask_secret(effective_openrouter),
        cloudinary_cloud_name=effective_cloud_name,
        cloudinary_api_key=effective_cdn_key,
        cloudinary_api_secret=mask_secret(effective_cdn_secret),
        google_client_id=effective_google,
        smtp_host=config.smtp_host or settings.SMTP_HOST,
        smtp_port=config.smtp_port or settings.SMTP_PORT,
        smtp_user=config.smtp_user or settings.SMTP_USER,
        smtp_password=mask_secret(effective_smtp_pass),
        smtp_from_email=config.smtp_from_email or settings.EMAILS_FROM_EMAIL,
        free_user_provider=config.free_user_provider,
        free_user_model=config.free_user_model,
        vip_user_provider=config.vip_user_provider,
        vip_user_model=config.vip_user_model,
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
    google_id: str | None = None
    total_tokens_used: int = 0
    total_conversations: int = 0
    created_at: Any


class AdminCharacterResponse(BaseModel):
    id: uuid.UUID
    name: str
    title: str
    description: str | None = None
    system_prompt: str
    greeting: str | None = None
    avatar_url: str | None = None
    category: str = "General"
    is_public: bool
    creator_id: uuid.UUID | None = None
    creator_email: str | None = None
    created_at: Any
