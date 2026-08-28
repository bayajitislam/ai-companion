import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.character import CharacterResponse


class FeaturedCharacterItem(BaseModel):
    id: uuid.UUID
    character_id: uuid.UUID
    display_order: int
    character: CharacterResponse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FeaturedCharacterListResponse(BaseModel):
    is_enabled: bool = True
    items: List[FeaturedCharacterItem]
    max_allowed: int = 10


class FeaturedCharacterAddRequest(BaseModel):
    character_id: uuid.UUID
    display_order: Optional[int] = Field(None, ge=1, le=10)


class FeaturedCharacterReorderRequest(BaseModel):
    character_ids: List[uuid.UUID] = Field(..., max_length=10)


class FeaturedCharacterToggleRequest(BaseModel):
    is_enabled: bool
