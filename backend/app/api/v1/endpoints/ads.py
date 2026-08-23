from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_current_active_user, get_current_auth_context, get_db
from app.core.quota import get_start_of_day_utc, get_user_daily_quota_status
from app.models.config import AppConfig
from app.models.daily_bonus import UserDailyBonus
from app.models.user import User

router = APIRouter()


@router.get("/quota-status")
async def get_user_quota_status_endpoint(
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Get current user's daily AI message usage, limits, and rewarded ad bonus breakdown."""
    config_res = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = config_res.scalar_one_or_none() or AppConfig()
    
    # If guest user, return guest quota status
    if auth_context.is_guest:
        user_val = auth_context.guest_session
    else:
        user_val = auth_context.user

    return await get_user_daily_quota_status(db, user_val, config)


@router.post("/claim-reward")
async def claim_rewarded_ad_bonus(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Claim bonus AI messages after successfully watching a Rewarded Ad."""
    config_res = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = config_res.scalar_one_or_none() or AppConfig()

    rewarded_enabled = getattr(config, "rewarded_ads_enabled", True)
    if rewarded_enabled is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rewarded Ads bonus system is currently disabled by system administrator.",
        )

    today_date = get_start_of_day_utc().date()

    bonus_query = await db.execute(
        select(UserDailyBonus).where(
            UserDailyBonus.user_id == current_user.id,
            UserDailyBonus.bonus_date == today_date,
        )
    )
    user_bonus = bonus_query.scalar_one_or_none()

    bonus_amount = getattr(config, "rewarded_ad_bonus_messages", 5) or 5

    if user_bonus:
        user_bonus.bonus_messages += bonus_amount
    else:
        user_bonus = UserDailyBonus(
            user_id=current_user.id,
            bonus_date=today_date,
            bonus_messages=bonus_amount,
        )
        db.add(user_bonus)

    await db.commit()
    await db.refresh(user_bonus)

    status_info = await get_user_daily_quota_status(db, current_user, config)
    return {
        "success": True,
        "bonus_added": bonus_amount,
        "total_bonus_today": user_bonus.bonus_messages,
        "message": f"Successfully claimed +{bonus_amount} bonus AI messages!",
        "quota_status": status_info,
    }
