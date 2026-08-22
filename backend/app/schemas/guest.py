import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class GuestSessionCreate(BaseModel):
    device_uuid: Optional[str] = None
    first_character_id: Optional[uuid.UUID] = None


class GuestSessionResponse(BaseModel):
    access_token: Optional[str] = None
    token_type: str = "bearer"
    guest_token: str
    guest_id: uuid.UUID
    device_uuid: Optional[str] = None
    already_converted: bool = False
    featured_character_id: Optional[uuid.UUID] = None
    featured_character_ids: List[uuid.UUID] = []
    guest_ai_replies_remaining: int = 1
    expires_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnalyticsEventCreate(BaseModel):
    event_name: str
    guest_token: Optional[str] = None
    character_id: Optional[uuid.UUID] = None
    metadata_json: Optional[dict] = None


class GuestChatRequest(BaseModel):
    guest_token: Optional[str] = None
    character_id: uuid.UUID
    message: str = Field(..., max_length=2000)


class GuestChatResponse(BaseModel):
    character_id: uuid.UUID
    character_name: str
    reply: str
    guest_ai_replies_remaining: int
    registration_required: bool = False
