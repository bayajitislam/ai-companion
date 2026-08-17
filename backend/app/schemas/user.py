import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

from app.core.disposable_emails import is_disposable_email


class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None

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


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    password: Optional[str] = None


class UserResponse(UserBase):
    id: uuid.UUID
    is_active: bool
    is_superuser: bool
    is_verified: bool
    is_premium: bool = False
    google_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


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
