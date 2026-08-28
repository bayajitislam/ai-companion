"""Public Home Feed configuration endpoint.

Returns banner and recommendation settings needed by Flutter for:
- Global promotional banner ON/OFF
- Banner placement frequency (chars between each banner)
- Whether recommendation engine is enabled (informational)

No authentication required — this is read-only public config.
"""
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.config import AppConfig

router = APIRouter()


class HomeConfigResponse(BaseModel):
    banners_enabled: bool
    banner_placement_frequency: int
    recommendations_enabled: bool

    model_config = {"from_attributes": True}


async def _get_or_create_config(db: AsyncSession) -> AppConfig:
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db.add(config)
        await db.commit()
        await db.refresh(config)
    return config


@router.get("/home/config", response_model=HomeConfigResponse)
async def get_home_config(
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Return home feed configuration for Flutter clients.

    Flutter uses this to:
    - Show or hide promotional banner slots
    - Determine banner placement frequency
    - Know whether personalized recommendations are active
    """
    config = await _get_or_create_config(db)
    return HomeConfigResponse(
        banners_enabled=config.promotional_banners_enabled,
        banner_placement_frequency=config.banner_placement_frequency,
        recommendations_enabled=config.home_recommendations_enabled,
    )
