import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class CharacterBase(BaseModel):
    name: str
    title: str
    description: Optional[str] = None
    system_prompt: str
    greeting: Optional[str] = None
    avatar_url: Optional[str] = None
    category: str = "General"
    is_public: bool = True
    access_level: str = "FREE"
    is_featured: bool = False
    is_active: bool = True


class CharacterCreate(CharacterBase):
    is_public: bool = False


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    greeting: Optional[str] = None
    avatar_url: Optional[str] = None
    category: Optional[str] = None
    is_public: Optional[bool] = None
    access_level: Optional[str] = None
    is_featured: Optional[bool] = None
    is_active: Optional[bool] = None


class CharacterResponse(CharacterBase):
    id: uuid.UUID
    creator_id: Optional[uuid.UUID] = None
    created_at: datetime
    access_code: Optional[str] = None
    locked: Optional[bool] = None

    model_config = ConfigDict(from_attributes=True)
