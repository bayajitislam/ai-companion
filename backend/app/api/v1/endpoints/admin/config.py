"""Admin config management routes — GET/PUT /admin/config and GET /admin/config/env-status."""
from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db, invalidate_system_config_cache
from app.core.config import settings
from app.models.config import AppConfig
from app.models.user import User
from app.schemas.config import (
    AppConfigResponse,
    AppConfigUpdate,
    EnvStatusItem,
    EnvStatusResponse,
)
from app.services.audit_service import log_admin_action
from .shared import build_masked_config_response

router = APIRouter()


@router.get("/config", response_model=AppConfigResponse)
async def get_app_config(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Fetch remote configuration with masked secrets for browser protection."""
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db.add(config)
        await db.commit()
        await db.refresh(config)
    return build_masked_config_response(config)


@router.get("/config/env-status", response_model=EnvStatusResponse)
async def get_env_status(
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Read-only Inspector for server environment configuration status.

    Protects secrets: Returns ONLY whether each environment secret is configured or missing.
    No secret credentials or raw strings are ever transmitted.
    """
    db_details = "Not Configured"
    if settings.DATABASE_URL and settings.DATABASE_URL.strip():
        url = settings.DATABASE_URL.strip()
        if "@" in url:
            host_part = url.split("@")[-1].split("/")[0]
            if "supabase" in host_part.lower():
                db_details = f"Supabase Cloud ({host_part})"
            elif any(h in host_part.lower() for h in ["localhost", "127.0.0.1", "postgres", "db"]):
                db_details = f"Local Container ({host_part})"
            else:
                db_details = f"Remote Postgres ({host_part})"
        else:
            db_details = "Connected"

    items = [
        EnvStatusItem(
            key="GEMINI_API_KEY",
            name="Google Gemini AI API Key",
            category="AI Provider",
            is_configured=bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip()),
            description="Primary AI gateway model provider for companion conversations.",
        ),
        EnvStatusItem(
            key="OPENAI_API_KEY",
            name="OpenAI API Key (Optional)",
            category="AI Provider",
            is_configured=bool(settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.strip()),
            description="Optional secondary AI provider fallback (GPT-4o / GPT-4o-mini).",
        ),
        EnvStatusItem(
            key="DEEPSEEK_API_KEY",
            name="DeepSeek API Key (Optional)",
            category="AI Provider",
            is_configured=bool(settings.DEEPSEEK_API_KEY and settings.DEEPSEEK_API_KEY.strip()),
            description="Optional secondary AI provider for DeepSeek V3/R1 models.",
        ),
        EnvStatusItem(
            key="OPENROUTER_API_KEY",
            name="OpenRouter API Key (Optional)",
            category="AI Provider",
            is_configured=bool(settings.OPENROUTER_API_KEY and settings.OPENROUTER_API_KEY.strip()),
            description="Optional custom model routing gateway.",
        ),
        EnvStatusItem(
            key="DATABASE_URL",
            name="PostgreSQL Database Connection",
            category="Database & Security",
            is_configured=bool(settings.DATABASE_URL and settings.DATABASE_URL.strip()),
            description="Active database target and host connection type.",
            details=db_details,
        ),
        EnvStatusItem(
            key="SECRET_KEY",
            name="JWT Token Signing Secret",
            category="Database & Security",
            is_configured=bool(settings.SECRET_KEY and settings.SECRET_KEY.strip()),
            description="Server secret key used for signing authentication JWT tokens.",
        ),
        EnvStatusItem(
            key="GOOGLE_CLIENT_ID",
            name="Google OAuth Client ID",
            category="Authentication",
            is_configured=bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_ID.strip()),
            description="1-Tap Google authentication for Android and Web clients.",
        ),
        EnvStatusItem(
            key="SMTP_PASSWORD",
            name="SMTP Mail Server Password",
            category="Email & Communications",
            is_configured=bool(
                settings.SMTP_PASSWORD
                and settings.SMTP_PASSWORD.strip()
                and "YOUR_SPACESHIP" not in settings.SMTP_PASSWORD
            ),
            description="SMTP server credentials for system emails and password resets.",
        ),
        EnvStatusItem(
            key="CLOUDINARY_API_KEY",
            name="Cloudinary CDN Credentials",
            category="Storage & Media",
            is_configured=bool(settings.CLOUDINARY_API_KEY and settings.CLOUDINARY_API_KEY.strip()),
            description="Cloudinary CDN storage for character avatar uploads.",
        ),
        EnvStatusItem(
            key="GOOGLE_PLAY_SERVICE_ACCOUNT_JSON",
            name="Google Play Billing Service Account",
            category="Monetization & Webhooks",
            is_configured=bool(
                settings.GOOGLE_PLAY_SERVICE_ACCOUNT_JSON
                and settings.GOOGLE_PLAY_SERVICE_ACCOUNT_JSON.strip()
            ),
            description="Service account JSON used by backend to verify & acknowledge Google Play subscriptions.",
        ),
        EnvStatusItem(
            key="GOOGLE_PLAY_RTDN_TOKEN",
            name="Google Play RTDN Pub/Sub Secret",
            category="Monetization & Webhooks",
            is_configured=bool(
                settings.GOOGLE_PLAY_RTDN_TOKEN
                and settings.GOOGLE_PLAY_RTDN_TOKEN.strip()
                and "YOUR_SECRET" not in settings.GOOGLE_PLAY_RTDN_TOKEN
            ),
            description="Authorization token to authenticate incoming Google Play RTDN Pub/Sub webhook pushes.",
        ),
    ]
    return EnvStatusResponse(items=items)


@router.put("/config", response_model=AppConfigResponse)
async def update_app_config(
    body: AppConfigUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Update database-backed operational settings.

    SECURITY ENFORCEMENT: Server environment secrets (.env / Docker vars) CANNOT be mutated
    via Web API requests. Environment credentials must remain strictly server-side.
    """
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db.add(config)

    # Safe operational fields stored in AppConfig database table
    OPERATIONAL_FIELDS = {
        "admob_enabled",
        "ad_banner_unit_id",
        "ad_interstitial_unit_id",
        "ad_rewarded_unit_id",
        "max_daily_free_messages",
        "guest_experience_enabled",
        "guest_ai_replies_limit",
        "guest_avatar_url",
        "interstitial_ad_frequency",
        "rewarded_ad_bonus_messages",
        "rewarded_ads_enabled",
        "vip_limits_enabled",
        "vip_daily_ai_limit",
        "maintenance_mode",
        "daily_streak_banner_enabled",
        "ai_generation_enabled",
        "ai_system_prompt_preamble",
        "global_daily_ai_limit",
        "min_supported_version",
        "latest_version",
        "force_update_message",
        "play_store_url",
        "google_client_id",
        "free_user_provider",
        "free_user_model",
        "free_ai_key_id",
        "vip_user_provider",
        "vip_user_model",
        "vip_ai_key_id",
        # Home Recommendation Settings
        "home_recommendations_enabled",
        "home_exploration_pct",
        "home_recently_shown_cooldown_hours",
        # Banner Controls
        "promotional_banners_enabled",
        "banner_placement_frequency",
    }

    update_data = body.model_dump(exclude_unset=True)
    changed_fields = []

    # Validate non-negative bounds for numerical limits
    numeric_checks = {
        "max_daily_free_messages": 0,
        "guest_ai_replies_limit": 0,
        "interstitial_ad_frequency": 1,
        "rewarded_ad_bonus_messages": 0,
        "vip_daily_ai_limit": 0,
        "global_daily_ai_limit": 1,
        "home_exploration_pct": 0,
        "home_recently_shown_cooldown_hours": 1,
        "banner_placement_frequency": 2,
    }
    for field, min_val in numeric_checks.items():
        if field in update_data and update_data[field] is not None:
            if update_data[field] < min_val:
                from fastapi import HTTPException, status
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Value for '{field}' must be greater than or equal to {min_val}.",
                )

    for field, value in update_data.items():
        if value is None or field not in OPERATIONAL_FIELDS:
            continue
        current_val = getattr(config, field, None)
        if current_val != value:
            setattr(config, field, value)
            changed_fields.append(f"{field}: {current_val} -> {value}")

    if changed_fields:
        await db.commit()
        await db.refresh(config)
        invalidate_system_config_cache()
        await log_admin_action(
            db=db,
            admin_user=admin_user,
            action="update_app_config",
            target_type="config",
            target_id="1",
            details=f"Updated operational settings: {', '.join(changed_fields)}",
        )

    return build_masked_config_response(config)
