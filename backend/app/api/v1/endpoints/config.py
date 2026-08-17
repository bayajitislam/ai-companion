from typing import Any, Optional
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_optional_current_user
from app.models.config import AppConfig
from app.models.user import User
from app.schemas.config import MonetizationAdEligibilityResponse, PublicAppConfigResponse

router = APIRouter()


@router.get("", response_model=PublicAppConfigResponse)
async def get_public_app_config(
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Fetch public app remote configuration and AdMob control flags without exposing backend secrets."""
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()

    if not config:
        config = AppConfig(id=1)
        db.add(config)
        await db.commit()
        await db.refresh(config)

    return config


@router.get("/monetization/ad-eligibility", response_model=MonetizationAdEligibilityResponse)
async def get_ad_eligibility(
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
) -> Any:
    """Fetch safe remote AdMob configuration & VIP exclusion status for mobile clients."""
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()

    is_vip = bool(current_user and (current_user.is_premium or current_user.is_superuser))

    if not config:
        return MonetizationAdEligibilityResponse(user_is_vip=is_vip)

    return MonetizationAdEligibilityResponse(
        admob_enabled=config.admob_enabled,
        banner_unit_id=config.ad_banner_unit_id or "",
        interstitial_unit_id=config.ad_interstitial_unit_id or "",
        rewarded_unit_id=config.ad_rewarded_unit_id or "",
        interstitial_frequency=config.interstitial_ad_frequency,
        user_is_vip=is_vip,
    )
