"""Admin Home Feed Settings — GET/PATCH /admin/home/settings

Consolidated settings for:
- Recommendation engine ON/OFF
- Exploration percentage
- Recently-shown cooldown
- Featured characters toggle (delegates to existing featured_characters router)
- Promotional banners global switch
- Banner placement frequency
"""
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db, invalidate_system_config_cache
from app.models.config import AppConfig
from app.models.user import User
from app.services.audit_service import log_admin_action

router = APIRouter()


class HomeFeedSettingsResponse(BaseModel):
    recommendations_enabled: bool
    exploration_pct: int
    recently_shown_cooldown_hours: int
    featured_characters_enabled: bool
    banners_enabled: bool
    banner_placement_frequency: int

    model_config = {"from_attributes": True}


class HomeFeedSettingsUpdate(BaseModel):
    recommendations_enabled: Optional[bool] = None
    exploration_pct: Optional[int] = Field(None, ge=0, le=50)
    recently_shown_cooldown_hours: Optional[int] = Field(None, ge=1, le=168)
    featured_characters_enabled: Optional[bool] = None
    banners_enabled: Optional[bool] = None
    banner_placement_frequency: Optional[int] = Field(None, ge=2, le=20)

    @field_validator("exploration_pct")
    @classmethod
    def validate_exploration(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not (0 <= v <= 50):
            raise ValueError("exploration_pct must be between 0 and 50")
        return v

    @field_validator("recently_shown_cooldown_hours")
    @classmethod
    def validate_cooldown(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not (1 <= v <= 168):
            raise ValueError("recently_shown_cooldown_hours must be between 1 and 168")
        return v

    @field_validator("banner_placement_frequency")
    @classmethod
    def validate_frequency(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not (2 <= v <= 20):
            raise ValueError("banner_placement_frequency must be between 2 and 20")
        return v


async def _get_or_create_config(db: AsyncSession) -> AppConfig:
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    cfg = result.scalar_one_or_none()
    if not cfg:
        cfg = AppConfig(id=1)
        db.add(cfg)
        await db.commit()
        await db.refresh(cfg)
    return cfg


def _config_to_response(cfg: AppConfig) -> HomeFeedSettingsResponse:
    return HomeFeedSettingsResponse(
        recommendations_enabled=cfg.home_recommendations_enabled,
        exploration_pct=cfg.home_exploration_pct,
        recently_shown_cooldown_hours=cfg.home_recently_shown_cooldown_hours,
        featured_characters_enabled=cfg.home_featured_characters_enabled,
        banners_enabled=cfg.promotional_banners_enabled,
        banner_placement_frequency=cfg.banner_placement_frequency,
    )


@router.get("/home/settings", response_model=HomeFeedSettingsResponse)
async def get_home_feed_settings(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Return the current Home Feed settings for Admin UI."""
    cfg = await _get_or_create_config(db)
    return _config_to_response(cfg)


@router.patch("/home/settings", response_model=HomeFeedSettingsResponse)
async def update_home_feed_settings(
    payload: HomeFeedSettingsUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Update Home Feed settings. Only provided fields are changed."""
    cfg = await _get_or_create_config(db)

    changed_fields = []
    update_data = payload.model_dump(exclude_unset=True)

    field_map = {
        "recommendations_enabled": "home_recommendations_enabled",
        "exploration_pct": "home_exploration_pct",
        "recently_shown_cooldown_hours": "home_recently_shown_cooldown_hours",
        "featured_characters_enabled": "home_featured_characters_enabled",
        "banners_enabled": "promotional_banners_enabled",
        "banner_placement_frequency": "banner_placement_frequency",
    }

    for payload_field, model_field in field_map.items():
        if payload_field in update_data:
            new_val = update_data[payload_field]
            old_val = getattr(cfg, model_field, None)
            if old_val != new_val:
                setattr(cfg, model_field, new_val)
                changed_fields.append(f"{model_field}: {old_val} → {new_val}")

    if changed_fields:
        await db.commit()
        await db.refresh(cfg)
        invalidate_system_config_cache()
        await log_admin_action(
            db=db,
            admin_user=admin_user,
            action="update_home_feed_settings",
            target_type="config",
            target_id="1",
            details=f"Updated home feed settings: {', '.join(changed_fields)}",
        )

    return _config_to_response(cfg)
