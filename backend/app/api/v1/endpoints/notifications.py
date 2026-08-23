import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.notification import NotificationCampaign

router = APIRouter()


@router.post("/notifications/{campaign_id}/click", status_code=status.HTTP_200_OK)
async def record_notification_click(
    campaign_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Record a notification tap event from mobile telemetry for click analytics."""
    result = await db.execute(
        select(NotificationCampaign).where(NotificationCampaign.id == campaign_id)
    )
    campaign = result.scalar_one_or_none()

    if campaign:
        campaign.click_count += 1
        await db.commit()
        return {"detail": "Click telemetry recorded", "click_count": campaign.click_count}

    return {"detail": "Campaign not found or telemetry logged"}
