import json
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_current_active_user, get_current_auth_context, get_db
from app.core.conversation_policy import (
    MAX_DAILY_REWARDED_MESSAGES,
    MAX_REWARDED_GRANTS_PER_DAY,
    REWARDED_MESSAGES_PER_GRANT,
)
from app.core.quota import get_start_of_day_utc, get_user_daily_quota_status
from app.models.config import AppConfig
from app.models.daily_bonus import UserDailyBonus
from app.models.guest import AnalyticsEvent
from app.models.user import User

router = APIRouter()


class RewardClaimRequest(BaseModel):
    external_reward_id: Optional[str] = Field(
        None,
        description="Unique reward completion identifier from Google AdMob SDK / SSV to prevent duplicate claims",
    )
    ad_unit_id: Optional[str] = Field(None, description="Ad unit identifier")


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
    payload: Optional[RewardClaimRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Claim bonus AI messages (+5) after successfully completing a verified Rewarded Ad view."""
    config_res = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = config_res.scalar_one_or_none() or AppConfig()

    rewarded_enabled = getattr(config, "rewarded_ads_enabled", True)
    if rewarded_enabled is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rewarded Ads bonus system is currently disabled by system administrator.",
            headers={"X-Error-Code": "REWARDED_ADS_DISABLED"},
        )

    # 0. VIP & Guest Policy Enforcement
    if current_user.is_premium:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="VIP subscription users already enjoy 500 daily generations and an ad-free experience. Rewarded bonus ads are not applicable.",
            headers={"X-Error-Code": "VIP_REWARD_NOT_NEEDED"},
        )

    # 1. Anti-Replay / Duplicate Claim Protection
    if payload and payload.external_reward_id:
        reward_id_clean = payload.external_reward_id.strip()
        if reward_id_clean:
            existing_claim = await db.execute(
                select(AnalyticsEvent).where(
                    AnalyticsEvent.user_id == current_user.id,
                    AnalyticsEvent.event_name == "rewarded_messages_granted",
                    AnalyticsEvent.metadata_json.like(f"%{reward_id_clean}%"),
                )
            )
            if existing_claim.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This rewarded ad completion has already been claimed.",
                    headers={"X-Error-Code": "REWARD_ALREADY_CLAIMED"},
                )

    today_date = get_start_of_day_utc().date()

    # Atomic Row Lock on UserDailyBonus to prevent concurrent claim race conditions
    bonus_query = await db.execute(
        select(UserDailyBonus)
        .where(
            UserDailyBonus.user_id == current_user.id,
            UserDailyBonus.bonus_date == today_date,
        )
        .with_for_update()
    )
    user_bonus = bonus_query.scalar_one_or_none()

    bonus_amount = getattr(config, "rewarded_ad_bonus_messages", REWARDED_MESSAGES_PER_GRANT) or REWARDED_MESSAGES_PER_GRANT
    max_daily_allowed = bonus_amount * MAX_REWARDED_GRANTS_PER_DAY

    current_bonus_messages = user_bonus.bonus_messages if user_bonus else 0
    if current_bonus_messages >= max_daily_allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You have reached the maximum daily limit of {MAX_REWARDED_GRANTS_PER_DAY} rewarded ad bonuses ({max_daily_allowed} messages) for today. Come back tomorrow or upgrade to VIP.",
            headers={"X-Error-Code": "REWARDED_LIMIT_REACHED"},
        )

    if user_bonus:
        user_bonus.bonus_messages += bonus_amount
    else:
        user_bonus = UserDailyBonus(
            user_id=current_user.id,
            bonus_date=today_date,
            bonus_messages=bonus_amount,
        )
        db.add(user_bonus)

    # Record Immutable Reward Telemetry Event
    metadata_payload = {
        "bonus_amount": bonus_amount,
        "total_bonus_today": user_bonus.bonus_messages,
        "external_reward_id": payload.external_reward_id if payload else None,
        "ad_unit_id": payload.ad_unit_id if payload else None,
    }
    grant_event = AnalyticsEvent(
        user_id=current_user.id,
        event_name="rewarded_messages_granted",
        metadata_json=json.dumps(metadata_payload),
    )
    db.add(grant_event)

    await db.commit()
    await db.refresh(user_bonus)

    status_info = await get_user_daily_quota_status(db, current_user, config)
    return {
        "success": True,
        "bonus_added": bonus_amount,
        "total_bonus_today": user_bonus.bonus_messages,
        "grants_used_today": user_bonus.bonus_messages // bonus_amount,
        "grants_remaining_today": max(0, MAX_REWARDED_GRANTS_PER_DAY - (user_bonus.bonus_messages // bonus_amount)),
        "max_grants_per_day": MAX_REWARDED_GRANTS_PER_DAY,
        "message": f"Successfully claimed +{bonus_amount} bonus AI messages!",
        "quota_status": status_info,
    }
