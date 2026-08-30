from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class AIKeyConfigBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Label/name for this API Key configuration")
    provider: str = Field(default="gemini", description="AI Provider: gemini, openai, deepseek, openrouter")
    model_name: str = Field(default="gemini-3.1-flash-lite", description="Target model name, e.g. gemini-3.1-flash-lite, gpt-4o-mini")
    is_active: bool = Field(default=True, description="Whether this key is active for selection")
    input_price_per_1m: Optional[float] = Field(default=None, ge=0.0, description="Optional custom input price per 1M tokens ($ USD)")
    output_price_per_1m: Optional[float] = Field(default=None, ge=0.0, description="Optional custom output price per 1M tokens ($ USD)")


class AIKeyConfigCreate(AIKeyConfigBase):
    api_key: str = Field(..., min_length=4, description="Raw API key from provider. Will be encrypted at rest.")


class AIKeyConfigUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = Field(None, min_length=4, description="Optional new raw API key to replace existing.")
    is_active: Optional[bool] = None
    input_price_per_1m: Optional[float] = Field(None, ge=0.0)
    output_price_per_1m: Optional[float] = Field(None, ge=0.0)


class AIKeyConfigResponse(AIKeyConfigBase):
    id: int
    api_key_masked: str
    is_free_tier: bool = False
    is_vip_tier: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
