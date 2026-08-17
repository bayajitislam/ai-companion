from datetime import datetime, timedelta, timezone
import uuid
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_admin_user, get_db
from app.core.ip_guard import IPGuardMiddleware
from app.models.audit_log import AuditLog
from app.models.banned_ip import BannedIP
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.guest import AnalyticsEvent, GuestSession
from app.models.message import Message
from app.models.report import Report
from app.models.system_error_log import SystemErrorLog
from app.models.user import User
from app.core.character_access import CharacterAccessPolicy
from app.schemas.analytics import AnalyticsResponse, GuestFunnelMetrics
from app.schemas.audit_and_ip import AuditLogResponse, BannedIPCreate, BannedIPResponse
from app.schemas.character import CharacterResponse, CharacterUpdate
from app.schemas.config import AppConfigResponse, AppConfigUpdate
from app.schemas.report import ReportResponse, ReportUpdate
from app.schemas.telemetry import SystemErrorLogResponse
from app.services.audit_service import log_admin_action

router = APIRouter()

SECRET_MASK = "••••••••••••"
SECRET_FIELDS = {
    "gemini_api_key",
    "openai_api_key",
    "deepseek_api_key",
    "openrouter_api_key",
    "smtp_password",
    "cloudinary_api_secret",
}


def mask_secret(val: Optional[str]) -> Optional[str]:
    if val and val.strip():
        return SECRET_MASK
    return None


def build_masked_config_response(config: AppConfig) -> AppConfigResponse:
    return AppConfigResponse(
        id=config.id,
        admob_enabled=config.admob_enabled,
        ad_banner_unit_id=config.ad_banner_unit_id,
        ad_interstitial_unit_id=config.ad_interstitial_unit_id,
        ad_rewarded_unit_id=config.ad_rewarded_unit_id,
        max_daily_free_messages=config.max_daily_free_messages,
        maintenance_mode=config.maintenance_mode,
        ai_generation_enabled=config.ai_generation_enabled,
        global_daily_ai_limit=config.global_daily_ai_limit,
        gemini_api_key=mask_secret(config.gemini_api_key),
        openai_api_key=mask_secret(config.openai_api_key),
        deepseek_api_key=mask_secret(config.deepseek_api_key),
        openrouter_api_key=mask_secret(config.openrouter_api_key),
        cloudinary_cloud_name=config.cloudinary_cloud_name,
        cloudinary_api_key=config.cloudinary_api_key,
        cloudinary_api_secret=mask_secret(config.cloudinary_api_secret),
        google_client_id=config.google_client_id,
        smtp_host=config.smtp_host,
        smtp_port=config.smtp_port,
        smtp_user=config.smtp_user,
        smtp_password=mask_secret(config.smtp_password),
        smtp_from_email=config.smtp_from_email,
        free_user_provider=config.free_user_provider,
        free_user_model=config.free_user_model,
        vip_user_provider=config.vip_user_provider,
        vip_user_model=config.vip_user_model,
        updated_at=config.updated_at,
    )


class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminUserPremiumUpdate(BaseModel):
    is_premium: bool


class AdminUserSuperuserUpdate(BaseModel):
    is_superuser: bool


class AdminUserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str | None = None
    is_active: bool
    is_superuser: bool
    is_verified: bool
    is_premium: bool = False
    google_id: str | None = None
    total_tokens_used: int = 0
    total_conversations: int = 0
    created_at: Any


class AdminCharacterResponse(BaseModel):
    id: uuid.UUID
    name: str
    title: str
    description: str | None = None
    system_prompt: str
    greeting: str | None = None
    avatar_url: str | None = None
    category: str = "General"
    is_public: bool
    creator_id: uuid.UUID | None = None
    creator_email: str | None = None
    created_at: Any


@router.get("/config", response_model=AppConfigResponse)
async def get_app_config(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Fetch remote configuration with masked secrets for browser protection."""
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()

    if not config:
        config = AppConfig(id=1)
        db.add(config)
        await db.commit()
        await db.refresh(config)

    return build_masked_config_response(config)


@router.put("/config", response_model=AppConfigResponse)
async def update_app_config(
    body: AppConfigUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Update remote configuration while protecting existing secret keys from accidental overwrite."""
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()

    if not config:
        config = AppConfig(id=1)
        db.add(config)

    update_data = body.model_dump(exclude_unset=True)
    changed_fields = []
    for field, value in update_data.items():
        if value is None:
            continue
        current_val = getattr(config, field, None)
        if field in SECRET_FIELDS:
            if value == SECRET_MASK:
                continue
            if isinstance(value, str) and value.strip() == "":
                if current_val is not None:
                    setattr(config, field, None)
                    changed_fields.append(f"{field} cleared")
            else:
                if current_val != value:
                    setattr(config, field, value)
                    changed_fields.append(f"{field} updated")
        else:
            if current_val != value:
                setattr(config, field, value)
                changed_fields.append(f"{field}: {current_val} -> {value}")

    if changed_fields:
        await db.commit()
        await db.refresh(config)

        # Record Admin Audit Log only when settings actually change
        await log_admin_action(
            db=db,
            admin_user=admin_user,
            action="update_app_config",
            target_type="config",
            target_id="1",
            details=f"Updated: {', '.join(changed_fields)}",
        )

    return build_masked_config_response(config)


# ==========================================
# AUDIT LOGS & IP INTRUSION DEFENSE
# ==========================================

@router.get("/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Fetch system audit log records."""
    result = await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100))
    return result.scalars().all()


@router.get("/banned-ips", response_model=List[BannedIPResponse])
async def list_banned_ips(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """List all blocked IP addresses."""
    result = await db.execute(select(BannedIP).order_by(BannedIP.created_at.desc()))
    return result.scalars().all()


@router.post("/banned-ips", response_model=BannedIPResponse, status_code=status.HTTP_201_CREATED)
async def ban_ip(
    body: BannedIPCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Block an IP address manually to defend against malicious attacks."""
    ip_str = body.ip_address.strip()
    result = await db.execute(select(BannedIP).where(BannedIP.ip_address == ip_str))
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    banned_entry = BannedIP(
        ip_address=ip_str,
        reason=body.reason,
    )
    db.add(banned_entry)
    await db.commit()
    await db.refresh(banned_entry)

    # Refresh in-memory middleware cache
    await IPGuardMiddleware.refresh_banned_ips()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="ban_ip",
        target_type="ip",
        target_id=ip_str,
        details=f"Blocked IP {ip_str}. Reason: {body.reason}",
    )

    return banned_entry


@router.delete("/banned-ips/{ip_address}")
async def unban_ip(
    ip_address: str,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Unblock an IP address."""
    ip_str = ip_address.strip()
    result = await db.execute(select(BannedIP).where(BannedIP.ip_address == ip_str))
    banned_entry = result.scalar_one_or_none()

    if not banned_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="IP address not found in blocklist."
        )

    await db.delete(banned_entry)
    await db.commit()

    # Refresh in-memory middleware cache
    await IPGuardMiddleware.refresh_banned_ips()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="unban_ip",
        target_type="ip",
        target_id=ip_str,
        details=f"Unblocked IP {ip_str}",
    )

    return {"message": f"IP {ip_str} has been unblocked successfully."}


@router.get("/reports", response_model=List[ReportResponse])
async def list_reports(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """List user safety and content reports."""
    result = await db.execute(select(Report).order_by(Report.created_at.desc()))
    return result.scalars().all()


@router.put("/reports/{report_id}", response_model=ReportResponse)
async def update_report_status(
    report_id: uuid.UUID,
    body: ReportUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Update report review status (pending, reviewed, resolved, dismissed)."""
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found"
        )

    report.status = body.status
    await db.commit()
    await db.refresh(report)

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="update_report_status",
        target_type="report",
        target_id=str(report_id),
        details=f"Status set to {body.status}",
    )

    return report


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_system_analytics(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Calculate system signups, active users, chat messages, token consumption, and model breakdown."""
    users_total = (await db.execute(select(func.count(User.id)))).scalar() or 0
    active_users = (await db.execute(select(func.count(User.id)).where(User.is_active == True))).scalar() or 0  # noqa: E712
    verified_users = (await db.execute(select(func.count(User.id)).where(User.is_verified == True))).scalar() or 0  # noqa: E712

    total_convs = (await db.execute(select(func.count(Conversation.id)))).scalar() or 0
    total_msgs = (await db.execute(select(func.count(Message.id)))).scalar() or 0

    total_tokens = (await db.execute(select(func.sum(Message.tokens_used)))).scalar() or 0
    total_cost_usd = (await db.execute(select(func.sum(Message.cost_usd)))).scalar() or 0.0

    pending_reports = (await db.execute(select(func.count(Report.id)).where(Report.status == "pending"))).scalar() or 0

    model_stats = (
        await db.execute(
            select(
                Message.model_used,
                func.sum(Message.input_tokens).label("in_tokens"),
                func.sum(Message.output_tokens).label("out_tokens"),
                func.sum(Message.tokens_used).label("tot_tokens"),
                func.sum(Message.cost_usd).label("tot_cost"),
            )
            .where(Message.sender == "assistant")
            .group_by(Message.model_used)
        )
    ).all()

    breakdown = []
    for row in model_stats:
        breakdown.append(
            {
                "model_name": row.model_used or "gemini-2.5-flash",
                "input_tokens": row.in_tokens or 0,
                "output_tokens": row.out_tokens or 0,
                "total_tokens": row.tot_tokens or 0,
                "cost_usd": round(row.tot_cost or 0.0, 6),
            }
        )

    # Telemetry Error Log Aggregations
    total_error_logs = (await db.execute(select(func.count(SystemErrorLog.id)))).scalar() or 0
    ai_quota_errors = (
        await db.execute(
            select(func.count(SystemErrorLog.id)).where(
                SystemErrorLog.error_type.in_(["ai_quota_exceeded", "ai_api_error"])
            )
        )
    ).scalar() or 0
    smtp_errors = (
        await db.execute(
            select(func.count(SystemErrorLog.id)).where(
                SystemErrorLog.error_type == "smtp_delivery_failed"
            )
        )
    ).scalar() or 0

    recent_errors_result = await db.execute(
        select(SystemErrorLog).order_by(SystemErrorLog.created_at.desc()).limit(10)
    )
    recent_errors_objs = recent_errors_result.scalars().all()
    recent_errors = [
        {
            "id": str(err.id),
            "error_type": err.error_type,
            "severity": err.severity,
            "source": err.source,
            "message": err.message,
            "user_email": err.user_email,
            "created_at": err.created_at.isoformat(),
        }
        for err in recent_errors_objs
    ]

    return {
        "total_users": users_total,
        "active_users": active_users,
        "verified_users": verified_users,
        "total_conversations": total_convs,
        "total_messages": total_msgs,
        "total_tokens_used": total_tokens,
        "estimated_ai_cost_usd": round(total_cost_usd, 4),
        "pending_reports_count": pending_reports,
        "model_breakdown": breakdown,
        "total_error_logs": total_error_logs,
        "ai_quota_errors": ai_quota_errors,
        "smtp_errors": smtp_errors,
        "recent_errors": recent_errors,
    }


@router.get("/analytics/guest-funnel", response_model=GuestFunnelMetrics)
async def get_guest_funnel_analytics(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Compute guest acquisition, conversion rate, and funnel analytics."""
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    seven_days_ago = now - timedelta(days=7)
    thirty_days_ago = now - timedelta(days=30)

    # Guest session counts
    total_guests = (await db.execute(select(func.count(GuestSession.id)))).scalar() or 0
    guests_today = (
        await db.execute(
            select(func.count(GuestSession.id)).where(GuestSession.created_at >= today_start)
        )
    ).scalar() or 0

    guests_7d = (
        await db.execute(
            select(func.count(GuestSession.id)).where(GuestSession.created_at >= seven_days_ago)
        )
    ).scalar() or 0

    guests_30d = (
        await db.execute(
            select(func.count(GuestSession.id)).where(GuestSession.created_at >= thirty_days_ago)
        )
    ).scalar() or 0

    # Conversions & Rate
    total_conversions = (
        await db.execute(
            select(func.count(GuestSession.id)).where(GuestSession.converted_user_id.isnot(None))
        )
    ).scalar() or 0

    conversion_rate = (
        round((total_conversions / total_guests) * 100, 2) if total_guests > 0 else 0.0
    )

    # Total Guest AI Replies Used
    total_replies = (
        await db.execute(select(func.coalesce(func.sum(GuestSession.ai_replies_used), 0)))
    ).scalar() or 0

    # Funnel steps from AnalyticsEvent
    chat_started_count = (
        await db.execute(
            select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event_name == "guest_chat_started")
        )
    ).scalar() or 0

    gate_shown_count = (
        await db.execute(
            select(func.count(AnalyticsEvent.id)).where(AnalyticsEvent.event_name == "guest_login_gate_shown")
        )
    ).scalar() or 0

    converted_events_count = (
        await db.execute(
            select(func.count(AnalyticsEvent.id)).where(
                AnalyticsEvent.event_name == "guest_converted_to_registered_user"
            )
        )
    ).scalar() or 0

    return GuestFunnelMetrics(
        guests_today=guests_today,
        guests_7d=guests_7d,
        guests_30d=guests_30d,
        total_guests=total_guests,
        total_conversions=total_conversions,
        conversion_rate_pct=conversion_rate,
        total_guest_ai_replies=total_replies,
        funnel_sessions_created=total_guests,
        funnel_chat_started=chat_started_count or total_guests,
        funnel_gate_shown=gate_shown_count,
        funnel_converted=total_conversions or converted_events_count,
    )


@router.get("/error-logs", response_model=List[SystemErrorLogResponse])
async def list_system_error_logs(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Fetch system crash logs, API quota errors, SMTP errors, and Google OAuth telemetry."""
    result = await db.execute(select(SystemErrorLog).order_by(SystemErrorLog.created_at.desc()).limit(200))
    return result.scalars().all()


@router.delete("/error-logs/{error_id}")
async def delete_system_error_log(
    error_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Delete a specific error telemetry record after resolving it."""
    result = await db.execute(select(SystemErrorLog).where(SystemErrorLog.id == error_id))
    err_obj = result.scalar_one_or_none()
    if not err_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Error log record not found.")

    await db.delete(err_obj)
    await db.commit()
    return {"message": "Error log record cleared."}


@router.delete("/error-logs")
async def clear_all_system_error_logs(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Clear all system telemetry crash logs."""
    await db.execute(SystemErrorLog.__table__.delete())
    await db.commit()
    return {"message": "All error telemetry logs cleared."}


# ==========================================
# USER MANAGEMENT ADMIN ENDPOINTS
# ==========================================

@router.get("/users", response_model=List[AdminUserResponse])
async def list_all_users(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
    limit: int = 50,
    offset: int = 0,
    search: Optional[str] = None,
    filter: Optional[str] = None,  # all | active | banned | verified | google | premium
) -> Any:
    """List registered users with pagination, search, and filter support.
    Uses bulk aggregation to avoid N+1 queries on token/conversation counts.
    """
    query = select(User)

    # Server-side search by email or full_name
    if search:
        term = f"%{search.lower()}%"
        from sqlalchemy import or_
        query = query.where(
            or_(
                func.lower(User.email).like(term),
                func.lower(User.full_name).like(term),
            )
        )

    # Server-side filter
    if filter == "active":
        query = query.where(User.is_active == True)  # noqa: E712
    elif filter == "banned":
        query = query.where(User.is_active == False)  # noqa: E712
    elif filter == "verified":
        query = query.where(User.is_verified == True)  # noqa: E712
    elif filter == "google":
        query = query.where(User.google_id.isnot(None))
    elif filter == "premium":
        query = query.where(User.is_premium == True)  # noqa: E712

    # Total count for pagination metadata
    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    # Paginated user fetch
    result = await db.execute(query.order_by(User.created_at.desc()).limit(limit).offset(offset))
    users = result.scalars().all()

    if not users:
        return []

    user_ids = [u.id for u in users]

    # Bulk token aggregation — one query for all users, not one per user
    token_rows = (
        await db.execute(
            select(Conversation.user_id, func.sum(Message.tokens_used).label("total_tokens"))
            .join(Message, Message.conversation_id == Conversation.id)
            .where(Conversation.user_id.in_(user_ids))
            .group_by(Conversation.user_id)
        )
    ).all()
    token_map = {row.user_id: (row.total_tokens or 0) for row in token_rows}

    # Bulk conversation count — one query for all users
    conv_rows = (
        await db.execute(
            select(Conversation.user_id, func.count(Conversation.id).label("conv_count"))
            .where(Conversation.user_id.in_(user_ids))
            .group_by(Conversation.user_id)
        )
    ).all()
    conv_map = {row.user_id: row.conv_count for row in conv_rows}

    user_list = [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "is_active": u.is_active,
            "is_superuser": u.is_superuser,
            "is_verified": u.is_verified,
            "is_premium": u.is_premium,
            "google_id": u.google_id,
            "total_tokens_used": token_map.get(u.id, 0),
            "total_conversations": conv_map.get(u.id, 0),
            "created_at": u.created_at,
        }
        for u in users
    ]

    return user_list


@router.put("/users/{user_id}/status")
async def update_user_active_status(
    user_id: uuid.UUID,
    body: AdminUserStatusUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Ban/Block or activate a user account."""
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot ban your own superuser account.",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    user.is_active = body.is_active
    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="update_user_status",
        target_type="user",
        target_id=str(user_id),
        details=f"User {user.email} is_active set to {body.is_active}",
    )

    return {"message": f"User status updated to {'active' if body.is_active else 'banned'}."}


@router.put("/users/{user_id}/premium")
async def update_user_premium_status(
    user_id: uuid.UUID,
    body: AdminUserPremiumUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Grant or revoke VIP Premium status for a user."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    user.is_premium = body.is_premium
    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="update_user_premium",
        target_type="user",
        target_id=str(user_id),
        details=f"User {user.email} VIP Premium set to {body.is_premium}",
    )

    return {"message": f"User VIP Premium status updated to {body.is_premium}."}


@router.put("/users/{user_id}/superuser")
async def update_user_superuser_status(
    user_id: uuid.UUID,
    body: AdminUserSuperuserUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Promote or demote a user account to Superuser Admin status."""
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot modify superuser privileges for your own active account session.",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    target_user = result.scalar_one_or_none()

    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User account not found."
        )

    target_user.is_superuser = body.is_superuser
    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="update_user_superuser",
        target_type="user",
        target_id=str(user_id),
        details=f"User {target_user.email} is_superuser set to {body.is_superuser}",
    )

    return {"message": f"User {target_user.email} superuser status set to {body.is_superuser}."}


@router.delete("/users/{user_id}")
async def delete_user_by_admin(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Admin delete any user account and associated personal data."""
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own superuser account.",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    email = user.email
    await db.delete(user)
    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="delete_user",
        target_type="user",
        target_id=str(user_id),
        details=f"Deleted user {email}",
    )

    return {"message": "User account deleted successfully."}


# ==========================================
# CHARACTER MANAGEMENT ADMIN ENDPOINTS
# ==========================================

@router.get("/characters", response_model=List[AdminCharacterResponse])
async def list_all_characters_admin(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """List all system public and user private characters for administrative management."""
    result = await db.execute(
        select(Character)
        .options(selectinload(Character.creator))
        .order_by(Character.is_public.desc(), Character.created_at.desc())
    )
    characters = result.scalars().all()

    char_list = []
    for c in characters:
        char_list.append(
            {
                "id": c.id,
                "name": c.name,
                "title": c.title,
                "description": c.description,
                "system_prompt": c.system_prompt,
                "greeting": c.greeting,
                "avatar_url": c.avatar_url,
                "category": c.category,
                "is_public": c.is_public,
                "creator_id": c.creator_id,
                "creator_email": c.creator.email if c.creator else "System Default",
                "created_at": c.created_at,
            }
        )
    return char_list


@router.delete("/characters/{character_id}")
async def delete_character_by_admin(
    character_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Admin delete any public system character or user-created character."""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
        )

    name = character.name
    await db.delete(character)
    await db.commit()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="delete_character",
        target_type="character",
        target_id=str(character_id),
        details=f"Deleted character {name}",
    )

    return {"message": "Character deleted successfully."}


@router.put("/characters/{character_id}", response_model=CharacterResponse)
async def update_character_by_admin(
    character_id: uuid.UUID,
    char_in: CharacterUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Admin update character metadata, access level, active status, and featured waifu status."""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Character not found."
        )

    update_data = char_in.model_dump(exclude_unset=True)

    # Check if is_featured is being updated to True
    if update_data.get("is_featured") is True:
        # Check active status
        target_active = update_data.get("is_active", character.is_active)
        if not target_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Disabled or inactive characters cannot be set as the featured guest waifu.",
            )

        # Clear is_featured flag on all other characters
        await db.execute(
            update(Character)
            .where(Character.id != character_id)
            .values(is_featured=False)
        )

    for field, value in update_data.items():
        setattr(character, field, value)

    await db.commit()
    await db.refresh(character)

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="update_character_by_admin",
        target_type="character",
        target_id=str(character_id),
        details=f"Updated character {character.name} (featured={character.is_featured}, access={character.access_level}, active={character.is_active})",
    )

    eval_res = CharacterAccessPolicy.evaluate(character, user=admin_user)
    char_resp = CharacterResponse.model_validate(character)
    char_resp.access_code = eval_res["access_code"]
    char_resp.locked = eval_res["locked"]
    return char_resp
