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
    from dotenv import dotenv_values

    env_vals = dotenv_values(".env")

    effective_gemini = env_vals.get("GEMINI_API_KEY") or settings.GEMINI_API_KEY
    effective_openai = env_vals.get("OPENAI_API_KEY") or settings.OPENAI_API_KEY
    effective_deepseek = env_vals.get("DEEPSEEK_API_KEY") or settings.DEEPSEEK_API_KEY
    effective_openrouter = env_vals.get("OPENROUTER_API_KEY") or settings.OPENROUTER_API_KEY

    effective_smtp_pass = env_vals.get("SMTP_PASSWORD") or settings.SMTP_PASSWORD
    effective_google = env_vals.get("GOOGLE_CLIENT_ID") or settings.GOOGLE_CLIENT_ID
    effective_cloud_name = env_vals.get("CLOUDINARY_CLOUD_NAME") or settings.CLOUDINARY_CLOUD_NAME
    effective_cdn_key = env_vals.get("CLOUDINARY_API_KEY") or settings.CLOUDINARY_API_KEY
    effective_cdn_secret = env_vals.get("CLOUDINARY_API_SECRET") or settings.CLOUDINARY_API_SECRET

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
        smtp_host=env_vals.get("SMTP_HOST") or settings.SMTP_HOST,
        smtp_port=int(env_vals.get("SMTP_PORT") or settings.SMTP_PORT or 587),
        smtp_user=env_vals.get("SMTP_USER") or settings.SMTP_USER,
        smtp_password=mask_secret(effective_smtp_pass),
        smtp_from_email=env_vals.get("EMAILS_FROM_EMAIL") or settings.EMAILS_FROM_EMAIL,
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
    access_level: str = "GUEST_ALLOWED"
    is_featured: bool = False
    is_active: bool = True
    creator_id: uuid.UUID | None = None
    creator_email: str | None = None
    created_at: Any
