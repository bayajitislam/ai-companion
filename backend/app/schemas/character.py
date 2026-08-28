import json
import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, field_validator


class CharacterBase(BaseModel):
    name: str
    title: str
    tagline: Optional[str] = None
    description: Optional[str] = None
    system_prompt: str
    greeting: Optional[str] = None
    avatar_url: Optional[str] = None
    banner_url: Optional[str] = None
    personality_tags: Optional[List[str]] = None
    relationship_status: Optional[str] = None
    category: str = "General"
    is_public: bool = True
    access_level: str = "FREE"
    is_featured: bool = False
    is_active: bool = True

    @field_validator("personality_tags", mode="before")
    @classmethod
    def parse_personality_tags(cls, v):
        if isinstance(v, str):
            if not v.strip():
                return []
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [str(x) for x in parsed]
            except Exception:
                return [x.strip() for x in v.split(",") if x.strip()]
        return v


class CharacterCreate(CharacterBase):
    is_public: bool = False


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    title: Optional[str] = None
    tagline: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    greeting: Optional[str] = None
    avatar_url: Optional[str] = None
    banner_url: Optional[str] = None
    personality_tags: Optional[List[str]] = None
    relationship_status: Optional[str] = None
    category: Optional[str] = None
    is_public: Optional[bool] = None
    access_level: Optional[str] = None
    is_featured: Optional[bool] = None
    is_active: Optional[bool] = None

    @field_validator("personality_tags", mode="before")
    @classmethod
    def parse_personality_tags(cls, v):
        if isinstance(v, str):
            if not v.strip():
                return []
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [str(x) for x in parsed]
            except Exception:
                return [x.strip() for x in v.split(",") if x.strip()]
        return v


class CharacterResponse(CharacterBase):
    id: uuid.UUID
    creator_id: Optional[uuid.UUID] = None
    created_at: datetime
    access_code: Optional[str] = None
    locked: Optional[bool] = None
    is_favorite: bool = False
    approval_status: str = "approved"
    rejection_reason: Optional[str] = None
    is_deleted: bool = False
    total_time_spent_seconds: int = 0

    model_config = ConfigDict(from_attributes=True)


class CharacterModerationRequest(BaseModel):
    status: str  # "approved" or "rejected"
    reason: Optional[str] = None


class PaginatedCharacterResponse(BaseModel):
    items: List[CharacterResponse]
    next_cursor: Optional[str] = None
    has_more: bool = False

