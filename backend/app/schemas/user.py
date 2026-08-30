import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

from app.core.disposable_emails import is_disposable_email


class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None

    @field_validator("email")
    @classmethod
    def validate_non_disposable_email(cls, v: str) -> str:
        if is_disposable_email(v):
            raise ValueError(
                "Disposable or temporary email addresses are not allowed. Please use a standard email provider."
            )
        return v


class UserCreate(UserBase):
    password: str
    guest_token: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    guest_token: Optional[str] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    password: Optional[str] = None


class UserResponse(UserBase):
    id: uuid.UUID
    is_active: bool
    is_superuser: bool
    is_verified: bool
    is_premium: bool = False
    is_guest: bool = False
    deletion_scheduled_at: Optional[datetime] = None
    premium_until: Optional[datetime] = None
    role_tier: str = "regular"
    google_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserRegisterResponse(BaseModel):
    message: str = "A 6-digit verification code has been sent to your email address. Please verify your account."


class OTPRequest(BaseModel):
    email: EmailStr


class OTPVerify(BaseModel):
    email: EmailStr
    otp_code: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp_code: str
    new_password: str


class UnifiedUserProfileResponse(BaseModel):
    id: str
    is_guest: bool = False
    email: Optional[str] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    is_verified: bool = False
    is_premium: bool = False
    is_superuser: bool = False
    deletion_scheduled_at: Optional[datetime] = None
    premium_until: Optional[datetime] = None
    role_tier: str = "regular"
    created_at: Optional[datetime] = None

    # Daily Usage & Quota Controls (Today)
    messages_sent_today: int = 0
    base_daily_limit: int = 50
    bonus_messages_today: int = 0
    total_allowed_today: int = 50
    remaining_messages_today: int = 50
    is_unlimited: bool = False

    # AI Cost Metrics
    estimated_ai_cost_today_usd: float = 0.0

    # Rewarded Ads Config
    rewarded_ads_enabled: bool = True
    rewarded_ad_bonus_per_view: int = 5

    # User Profile Activity Statistics
    favorites_count: int = 0
    total_messages_sent: int = 0
    daily_streak_days: int = 1
    reset_seconds_remaining: int = 0

    # Guest Session / Conversion Info
    guest_token: Optional[str] = None
    guest_session_id: Optional[str] = None
    is_converted_guest: bool = False
    is_google_user: bool = False

    model_config = ConfigDict(from_attributes=True)
