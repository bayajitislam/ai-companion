"""Admin security routes — audit logs, banned IPs, reports, and error logs."""
import uuid
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.core.ip_guard import IPGuardMiddleware
from app.models.audit_log import AuditLog
from app.models.banned_ip import BannedIP
from app.models.report import Report
from app.models.system_error_log import SystemErrorLog
from app.models.user import User
from app.schemas.audit_and_ip import AuditLogResponse, BannedIPCreate, BannedIPResponse
from app.schemas.report import ReportResponse, ReportUpdate
from app.schemas.telemetry import SystemErrorLogResponse
from app.services.audit_service import log_admin_action

router = APIRouter()


# ── Audit Logs ────────────────────────────────────────────────────────────────

@router.get("/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Fetch system audit log records."""
    result = await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100))
    return result.scalars().all()


# ── Banned IPs ────────────────────────────────────────────────────────────────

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

    banned_entry = BannedIP(ip_address=ip_str, reason=body.reason)
    db.add(banned_entry)
    await db.commit()
    await db.refresh(banned_entry)
    await IPGuardMiddleware.refresh_banned_ips()
    await log_admin_action(
        db=db, admin_user=admin_user, action="ban_ip",
        target_type="ip", target_id=ip_str,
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IP address not found in blocklist.")

    await db.delete(banned_entry)
    await db.commit()
    await IPGuardMiddleware.refresh_banned_ips()
    await log_admin_action(
        db=db, admin_user=admin_user, action="unban_ip",
        target_type="ip", target_id=ip_str,
        details=f"Unblocked IP {ip_str}",
    )
    return {"message": f"IP {ip_str} has been unblocked successfully."}


# ── Reports ───────────────────────────────────────────────────────────────────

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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    report.status = body.status
    await db.commit()
    await db.refresh(report)
    await log_admin_action(
        db=db, admin_user=admin_user, action="update_report_status",
        target_type="report", target_id=str(report_id),
        details=f"Status set to {body.status}",
    )
    return report


# ── Error Logs ────────────────────────────────────────────────────────────────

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
    # Task 11 Fix 5: Audit-log deletion so erasing telemetry is itself traceable.
    await log_admin_action(
        db=db, admin_user=admin_user, action="delete_error_log",
        target_type="error_log", target_id=str(error_id),
        details=f"Deleted error log record {error_id}",
    )
    return {"message": "Error log record cleared."}


@router.delete("/error-logs")
async def clear_all_system_error_logs(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Clear all system telemetry crash logs."""
    # Task 11 Fix 5: Count records before bulk deletion so the audit entry is meaningful.
    count = (await db.execute(
        select(func.count(SystemErrorLog.id))
    )).scalar() or 0
    await db.execute(SystemErrorLog.__table__.delete())
    await db.commit()
    # Audit-log the bulk clear so erasing all telemetry is itself traceable.
    await log_admin_action(
        db=db, admin_user=admin_user, action="clear_all_error_logs",
        target_type="error_log", target_id="bulk",
        details=f"Cleared all system error telemetry logs ({count} records deleted)",
    )
    return {"message": "All error telemetry logs cleared."}
