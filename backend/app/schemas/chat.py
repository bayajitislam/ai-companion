import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.character import CharacterResponse


class ConversationCreate(BaseModel):
    character_id: uuid.UUID


class ConversationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    character_id: uuid.UUID
    title: Optional[str] = None
    character: Optional[CharacterResponse] = None
    is_archived: bool = False
    last_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageCreate(BaseModel):
    content: str = Field(..., max_length=10000)
    idempotency_key: Optional[str] = None


class MessageResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    sender: str
    content: str
    idempotency_key: Optional[str] = None
    tokens_used: int
    created_at: datetime
    show_interstitial_ad: bool = False
    ad_unit_id: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
