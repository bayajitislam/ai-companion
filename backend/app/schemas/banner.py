import re
import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _validate_safe_url(url: str, field_name: str) -> str:
    cleaned = url.strip()
    if not re.match(r"^https?://", cleaned, re.IGNORECASE):
        raise ValueError(f"{field_name} must use http:// or https:// protocol. Dangerous URL schemes are forbidden.")
    if len(cleaned) > 1024:
        raise ValueError(f"{field_name} cannot exceed 1024 characters.")
    return cleaned


class BannerBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    media_url: str = Field(..., max_length=1024)
    media_type: str = Field("image", description="Media format: 'image' or 'gif'")
    destination_url: str = Field(..., max_length=1024)
    is_active: bool = True
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    @field_validator("destination_url")
    @classmethod
    def validate_destination_url(cls, v: str) -> str:
        return _validate_safe_url(v, "Destination URL")

    @field_validator("media_url")
    @classmethod
    def validate_media_url(cls, v: str) -> str:
        return _validate_safe_url(v, "Media URL")

    @field_validator("media_type")
    @classmethod
    def validate_media_type(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if cleaned not in ("image", "gif"):
            raise ValueError("Media type must be 'image' or 'gif'.")
        return cleaned

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValueError("end_time must be strictly after start_time.")
        return self


class BannerCreate(BannerBase):
    pass


class BannerUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    media_url: Optional[str] = Field(None, max_length=1024)
    media_type: Optional[str] = None
    destination_url: Optional[str] = Field(None, max_length=1024)
    is_active: Optional[bool] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    @field_validator("destination_url")
    @classmethod
    def validate_destination_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return _validate_safe_url(v, "Destination URL")
        return v

    @field_validator("media_url")
    @classmethod
    def validate_media_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return _validate_safe_url(v, "Media URL")
        return v

    @field_validator("media_type")
    @classmethod
    def validate_media_type(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            cleaned = v.strip().lower()
            if cleaned not in ("image", "gif"):
                raise ValueError("Media type must be 'image' or 'gif'.")
            return cleaned
        return v

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                raise ValueError("end_time must be strictly after start_time.")
        return self


class BannerResponse(BannerBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    impressions_count: Optional[int] = None
    clicks_count: Optional[int] = None
    ctr: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class BannerEventCreate(BaseModel):
    session_id: Optional[str] = Field(None, max_length=64)
    idempotency_key: Optional[str] = Field(None, max_length=128)


class BannerEventResponse(BaseModel):
    status: str  # "recorded" | "duplicate_ignored"
    event_type: str
    banner_id: uuid.UUID
    event_id: Optional[uuid.UUID] = None


class BannerAnalyticsItem(BaseModel):
    banner_id: uuid.UUID
    title: str
    media_url: str
    media_type: str
    destination_url: str
    is_active: bool
    impressions: int
    clicks: int
    ctr: float

    model_config = ConfigDict(from_attributes=True)


class BannerAnalyticsSummary(BaseModel):
    period: str
    total_impressions: int
    total_clicks: int
    average_ctr: float
    banners: List[BannerAnalyticsItem]
