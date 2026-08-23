import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class DeviceTokenRegisterRequest(BaseModel):
    fcm_token: str
    push_enabled: bool = True


class SendTestNotificationRequest(BaseModel):
    email: EmailStr
    title: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=1)
    target_screen: Optional[str] = "/chats"


class BroadcastNotificationRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=1)
    target_screen: str = Field(default="/chats")


class NotificationCampaignResponse(BaseModel):
    id: uuid.UUID
    title: str
    body: str
    target_screen: str
    sent_count: int
    click_count: int
    created_at: datetime
    ctr_percent: float = 0.0


class NotificationAnalyticsResponse(BaseModel):
    total_campaigns: int
    total_sent: int
    total_clicks: int
    average_ctr_percent: float
    firebase_configured: bool = True
    campaigns: List[NotificationCampaignResponse]
