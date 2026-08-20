from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class PublicAppConfigResponse(BaseModel):
    id: int
    admob_enabled: bool
    ad_banner_unit_id: str
    ad_interstitial_unit_id: str
    ad_rewarded_unit_id: str
    max_daily_free_messages: int
    maintenance_mode: bool
    ai_generation_enabled: bool = True
    
    # App Release Version Control (Soft & Hard Updates)
    min_supported_version: str = "1.0.0"
    latest_version: str = "1.0.0"
    force_update_message: Optional[str] = "A critical update is required to continue using the application."
    play_store_url: Optional[str] = "https://play.google.com/store/apps/details?id=com.luma.ai"

    # Google Auth Public Settings
    google_client_id: Optional[str] = None

    free_user_provider: str = "gemini"
    free_user_model: str = "gemini-3.5-flash"
    vip_user_provider: str = "gemini"
    vip_user_model: str = "gemini-3.5-flash"
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AppConfigResponse(BaseModel):
    id: int
    admob_enabled: bool
    ad_banner_unit_id: str
    ad_interstitial_unit_id: str
    ad_rewarded_unit_id: str
    max_daily_free_messages: int
    maintenance_mode: bool
    ai_generation_enabled: bool = True
    global_daily_ai_limit: int = 10000

    # App Release Version Control (Soft & Hard Updates)
    min_supported_version: str = "1.0.0"
    latest_version: str = "1.0.0"
    force_update_message: Optional[str] = "A critical update is required to continue using the application."
    play_store_url: Optional[str] = "https://play.google.com/store/apps/details?id=com.luma.ai"

    # Provider Vault & Model Routing
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None

    # Cloud CDN Settings
    cloudinary_cloud_name: Optional[str] = None
    cloudinary_api_key: Optional[str] = None
    cloudinary_api_secret: Optional[str] = None

    # Google Auth Settings
    google_client_id: Optional[str] = None

    # Email SMTP Settings
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from_email: Optional[str] = None

    free_user_provider: str = "gemini"
    free_user_model: str = "gemini-3.5-flash"
    vip_user_provider: str = "gemini"
    vip_user_model: str = "gemini-3.5-flash"

    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AppConfigUpdate(BaseModel):
    admob_enabled: Optional[bool] = None
    ad_banner_unit_id: Optional[str] = None
    ad_interstitial_unit_id: Optional[str] = None
    ad_rewarded_unit_id: Optional[str] = None
    max_daily_free_messages: Optional[int] = None
    maintenance_mode: Optional[bool] = None
    ai_generation_enabled: Optional[bool] = None
    global_daily_ai_limit: Optional[int] = None

    min_supported_version: Optional[str] = None
    latest_version: Optional[str] = None
    force_update_message: Optional[str] = None
    play_store_url: Optional[str] = None

    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None

    cloudinary_cloud_name: Optional[str] = None
    cloudinary_api_key: Optional[str] = None
    cloudinary_api_secret: Optional[str] = None

    google_client_id: Optional[str] = None

    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from_email: Optional[str] = None

    free_user_provider: Optional[str] = None
    free_user_model: Optional[str] = None
    vip_user_provider: Optional[str] = None
    vip_user_model: Optional[str] = None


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
    items: list[EnvStatusItem]

