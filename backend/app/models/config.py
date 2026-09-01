from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AppConfig(Base):
    __tablename__ = "app_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    
    # AI Emergency Kill Switch & Global Limits
    ai_generation_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    global_daily_ai_limit: Mapped[int] = mapped_column(Integer, default=10000, nullable=False)
    ai_system_prompt_preamble: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # App Release Version Control (Soft & Hard Updates)
    min_supported_version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)
    latest_version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)
    force_update_message: Mapped[Optional[str]] = mapped_column(
        Text, default="A critical update is required to continue using the application.", nullable=True
    )
    play_store_url: Mapped[Optional[str]] = mapped_column(
        String(500), default="https://play.google.com/store/apps/details?id=com.lashara.ai", nullable=True
    )

    # AdMob Remote Controls
    admob_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ad_banner_unit_id: Mapped[str] = mapped_column(
        String(255), default="", nullable=False
    )
    ad_interstitial_unit_id: Mapped[str] = mapped_column(
        String(255), default="", nullable=False
    )
    ad_rewarded_unit_id: Mapped[str] = mapped_column(
        String(255), default="", nullable=False
    )
    max_daily_free_messages: Mapped[int] = mapped_column(
        Integer, default=50, nullable=False
    )
    rewarded_ad_bonus_messages: Mapped[int] = mapped_column(
        Integer, default=5, nullable=False
    )
    rewarded_ads_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    vip_limits_enabled: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    vip_daily_ai_limit: Mapped[int] = mapped_column(
        Integer, default=500, nullable=False
    )
    maintenance_mode: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    daily_streak_banner_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    home_featured_characters_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    # Home Recommendation Engine Controls
    home_recommendations_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    home_exploration_pct: Mapped[int] = mapped_column(
        Integer, default=20, nullable=False
    )
    home_recently_shown_cooldown_hours: Mapped[int] = mapped_column(
        Integer, default=24, nullable=False
    )

    # Promotional Banner Global Controls
    promotional_banners_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    banner_placement_frequency: Mapped[int] = mapped_column(
        Integer, default=4, nullable=False
    )
    
    # Guest Experience & Interstitial Ad Remote Controls
    guest_experience_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    guest_ai_replies_limit: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    guest_avatar_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    interstitial_ad_frequency: Mapped[int] = mapped_column(Integer, default=10, nullable=False)

    # Provider API Key Vault (Server-side Encrypted/Protected)
    gemini_api_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    openai_api_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deepseek_api_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    openrouter_api_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Cloud CDN Storage Credentials
    cloudinary_cloud_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    cloudinary_api_key: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    cloudinary_api_secret: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Google Auth OAuth Credentials
    google_client_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Email SMTP Credentials (for OTP Verification & Password Resets)
    smtp_host: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    smtp_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    smtp_user: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    smtp_password: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    smtp_from_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Free Tier AI Router & Dynamic Key Assignment
    free_user_provider: Mapped[str] = mapped_column(String(50), default="gemini", nullable=False)
    free_user_model: Mapped[str] = mapped_column(String(100), default="gemini-3.1-flash-lite", nullable=False)
    free_ai_key_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # VIP Premium Tier AI Router & Dynamic Key Assignment
    vip_user_provider: Mapped[str] = mapped_column(String(50), default="gemini", nullable=False)
    vip_user_model: Mapped[str] = mapped_column(String(100), default="gemini-3.1-flash-lite", nullable=False)
    vip_ai_key_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
