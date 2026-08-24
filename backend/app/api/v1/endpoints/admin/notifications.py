import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.notification import NotificationCampaign
from app.models.user import User
from app.schemas.notification import (
    BroadcastNotificationRequest,
    NotificationAnalyticsResponse,
    NotificationCampaignResponse,
    SendTestNotificationRequest,
)
from app.services.fcm_service import broadcast_fcm_notification, is_firebase_configured, send_fcm_notification

router = APIRouter()


@router.post("/notifications/send-test", status_code=status.HTTP_200_OK)
async def send_test_push_notification(
    payload: SendTestNotificationRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Send an instant test push notification to a specific user by email."""
    clean_email = payload.email.strip().lower()
    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    target_user = result.scalar_one_or_none()

    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with email '{payload.email}' was not found.",
        )

    if not target_user.fcm_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User '{payload.email}' has not registered a device FCM push token yet.",
        )

    sent = await send_fcm_notification(
        fcm_token=target_user.fcm_token,
        title=payload.title,
        body=payload.body,
        data_payload={
            "click_action": "FLUTTER_NOTIFICATION_CLICK",
            "target_screen": payload.target_screen or "/chats",
        },
    )

    return {
        "status": "success" if sent else "simulated",
        "detail": f"Test notification '{payload.title}' dispatched to {payload.email}",
        "target_screen": payload.target_screen or "/chats",
    }


@router.post("/notifications/broadcast", response_model=NotificationCampaignResponse, status_code=status.HTTP_201_CREATED)
async def broadcast_push_notification_campaign(
    payload: BroadcastNotificationRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Broadcast a custom push notification campaign to all active users with FCM tokens."""
    result = await db.execute(
        select(User.fcm_token)
        .distinct()
        .where(
            User.is_active == True,
            User.push_notifications_enabled == True,
            User.fcm_token.isnot(None),
        )
    )
    raw_tokens = result.scalars().all()
    # Deduplicate tokens while preserving order
    tokens = list(dict.fromkeys([t.strip() for t in raw_tokens if t and t.strip()]))

    campaign = NotificationCampaign(
        title=payload.title,
        body=payload.body,
        target_screen=payload.target_screen,
        sent_count=len(tokens),
        click_count=0,
    )
    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)

    if tokens:
        await broadcast_fcm_notification(
            fcm_tokens=tokens,
            title=payload.title,
            body=payload.body,
            target_screen=payload.target_screen,
            campaign_id=str(campaign.id),
        )

    return NotificationCampaignResponse(
        id=campaign.id,
        title=campaign.title,
        body=campaign.body,
        target_screen=campaign.target_screen,
        sent_count=campaign.sent_count,
        click_count=campaign.click_count,
        created_at=campaign.created_at,
        ctr_percent=0.0,
    )


@router.get("/notifications/analytics", response_model=NotificationAnalyticsResponse)
async def get_notification_campaign_analytics(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Fetch campaign history, total sent, clicks, and CTR metrics for Admin Dashboard."""
    result = await db.execute(
        select(NotificationCampaign).order_by(NotificationCampaign.created_at.desc())
    )
    campaigns = result.scalars().all()

    total_sent = sum(c.sent_count for c in campaigns)
    total_clicks = sum(c.click_count for c in campaigns)
    avg_ctr = (total_clicks / total_sent * 100) if total_sent > 0 else 0.0

    items = []
    for c in campaigns:
        ctr = (c.click_count / c.sent_count * 100) if c.sent_count > 0 else 0.0
        items.append(
            NotificationCampaignResponse(
                id=c.id,
                title=c.title,
                body=c.body,
                target_screen=c.target_screen,
                sent_count=c.sent_count,
                click_count=c.click_count,
                created_at=c.created_at,
                ctr_percent=round(ctr, 2),
            )
        )

    return NotificationAnalyticsResponse(
        total_campaigns=len(campaigns),
        total_sent=total_sent,
        total_clicks=total_clicks,
        average_ctr_percent=round(avg_ctr, 2),
        firebase_configured=is_firebase_configured(),
        campaigns=items,
    )
