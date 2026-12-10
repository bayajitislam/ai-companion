import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional
import aiosmtplib

import httpx
from app.core.config import settings
from app.models.config import AppConfig

logger = logging.getLogger("app.services.email")

RESERVED_NON_DELIVERABLE_DOMAINS = frozenset({
    "example.com",
    "example.org",
    "example.net",
    "localhost",
})
RESERVED_NON_DELIVERABLE_TLDS = (
    ".example",
    ".invalid",
    ".test",
    ".localhost",
    ".local",
)


def is_reserved_or_non_deliverable_email(email: Optional[str]) -> bool:
    """Return True for RFC 2606/6761 reserved or non-deliverable domains (e.g., @example.com)."""
    if not email or not isinstance(email, str) or "@" not in email:
        return True
    domain = email.strip().lower().rsplit("@", 1)[-1]
    if not domain or ("." not in domain and domain != "localhost"):
        return True
    if domain in RESERVED_NON_DELIVERABLE_DOMAINS or any(
        domain.endswith(f".{reserved}") for reserved in RESERVED_NON_DELIVERABLE_DOMAINS
    ):
        return True
    return any(domain.endswith(tld) for tld in RESERVED_NON_DELIVERABLE_TLDS)


async def _send_via_resend_http(
    to_email: str,
    subject: str,
    html_content: str,
    from_name: str = "Lashara",
    from_email: Optional[str] = None,
    resend_api_key: Optional[str] = None,
) -> bool:
    """Send email via Resend HTTP REST API over HTTPS (Port 443). Safe from all cloud SMTP blocks."""
    if is_reserved_or_non_deliverable_email(to_email):
        logger.warning(f"Skipping Resend delivery to reserved/non-deliverable address: {to_email}")
        return False

    api_key = (resend_api_key or getattr(settings, "RESEND_API_KEY", "") or "").strip()
    if not api_key:
        return False

    resend_from = (getattr(settings, "RESEND_FROM_EMAIL", "") or from_email or getattr(settings, "EMAILS_FROM_EMAIL", "") or "").strip()
    if resend_from and not any(resend_from.lower().endswith(pub) for pub in ["@gmail.com", "@yahoo.com", "@hotmail.com", "@outlook.com"]):
        if "@" not in resend_from:
            # If user specified just the domain like "updates.lashara.lotsofnetwork.com"
            resend_from = f"noreply@{resend_from}"
        sender_header = f"{from_name} <{resend_from}>"
    else:
        sender_header = f"{from_name} <onboarding@resend.dev>"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": sender_header,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_content,
                },
            )
            if resp.status_code in [200, 201]:
                email_id = resp.json().get("id", "ok") if resp.headers.get("content-type", "").startswith("application/json") else "ok"
                logger.info(f"Successfully delivered email to {to_email} via Resend HTTP API (Secondary Fallback). ID: {email_id}")
                return True
            else:
                logger.warning(f"Resend HTTP API returned status {resp.status_code}: {resp.text}")
                return False
    except Exception as e:
        logger.error(f"Resend HTTP API request failed: {e}")
        return False


async def send_otp_email(
    to_email: str,
    otp_code: str,
    subject: str = "Your Verification Code",
    config: Optional[AppConfig] = None,
) -> bool:
    """Send OTP email via dynamic SMTP configuration (Primary) with Resend HTTP API fallback (Secondary)."""
    if is_reserved_or_non_deliverable_email(to_email):
        logger.warning(f"Skipping OTP email delivery to reserved/non-deliverable address: {to_email}")
        return False
    
    # Extract dynamic SMTP credentials from Admin Vault or settings fallback
    smtp_host = (config.smtp_host if config and config.smtp_host else settings.SMTP_HOST) or "mail.spacemail.com"
    smtp_port = int((config.smtp_port if config and config.smtp_port else settings.SMTP_PORT) or 465)
    smtp_user = (config.smtp_user if config and config.smtp_user else settings.SMTP_USER) or ""
    smtp_password = (config.smtp_password if config and config.smtp_password else settings.SMTP_PASSWORD) or ""
    from_email = (config.smtp_from_email if config and config.smtp_from_email else settings.EMAILS_FROM_EMAIL) or "noreply@bayajitislam.com"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{subject}</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f6f9; margin: 0; padding: 20px; }}
            .container {{ max-width: 500px; margin: 0 auto; background-color: #ffffff; padding: 30px; border-radius: 10px; box-shadow: 0 4px 10px rgba(0,0,0,0.05); }}
            .header {{ text-align: center; color: #4F46E5; font-size: 24px; font-weight: bold; margin-bottom: 20px; }}
            .otp-box {{ background-color: #EEF2FF; border: 1px dashed #6366F1; text-align: center; padding: 15px; border-radius: 8px; font-size: 32px; font-weight: bold; letter-spacing: 5px; color: #312E81; margin: 20px 0; }}
            .footer {{ text-align: center; color: #6B7280; font-size: 12px; margin-top: 25px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">{settings.EMAILS_FROM_NAME}</div>
            <p>Hello,</p>
            <p>Your one-time security verification code is:</p>
            <div class="otp-box">{otp_code}</div>
            <p>This code will expire in <strong>10 minutes</strong>. Do not share this code with anyone.</p>
            <div class="footer">&copy; {settings.EMAILS_FROM_NAME}. All rights reserved.</div>
        </div>
    </body>
    </html>
    """

    # If SMTP password is not set or placeholder, check Resend or log to console
    if not smtp_password or smtp_password.startswith("YOUR_SPACESHIP"):
        resend_success = await _send_via_resend_http(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            from_name=settings.EMAILS_FROM_NAME,
            from_email=from_email,
        )
        if resend_success:
            return True

        print("\n=======================================================")
        print(f"[DEV EMAIL SIMULATOR] To: {to_email}")
        print(f"Subject: {subject}")
        print(f"OTP Code: {otp_code}")
        print("=======================================================\n")
        logger.info(f"Dev Email Simulator logged OTP {otp_code} for {to_email}")
        return True

    # 1. Primary Attempt: Send actual SMTP email
    message = MIMEMultipart("alternative")
    message["From"] = f"{settings.EMAILS_FROM_NAME} <{from_email}>"
    message["To"] = to_email
    message["Subject"] = subject
    message.attach(MIMEText(html_content, "html"))

    use_tls = (smtp_port == 465)
    start_tls = (smtp_port == 587)

    try:
        await aiosmtplib.send(
            message,
            hostname=smtp_host,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            use_tls=use_tls,
            start_tls=start_tls,
            timeout=8.0,
        )
        logger.info(f"Successfully sent OTP email to {to_email} via Primary SMTP ({smtp_host}:{smtp_port})")
        return True
    except Exception as primary_err:
        logger.warning(
            f"Primary SMTP delivery to {to_email} failed on port {smtp_port} ({primary_err}). Attempting 2nd option (Resend HTTP / Fallback)..."
        )
        # Log SMTP failure immediately to system error log
        try:
            from app.db.session import AsyncSessionLocal
            from app.services.telemetry import log_system_error
            async with AsyncSessionLocal() as _sess:
                await log_system_error(
                    db=_sess,
                    error_type="smtp_delivery_error",
                    severity="warning",
                    source=f"SMTP Primary ({smtp_host}:{smtp_port})",
                    message=f"Primary SMTP failed for {to_email}: {str(primary_err)}",
                    user_email=to_email,
                )
        except Exception:
            pass

    # 2. Secondary Option: Resend HTTP REST API over HTTPS 443 (Immune to SMTP port blocking)
    resend_sent = await _send_via_resend_http(
        to_email=to_email,
        subject=subject,
        html_content=html_content,
        from_name=settings.EMAILS_FROM_NAME,
        from_email=from_email,
    )
    if resend_sent:
        return True

    # 3. Tertiary Attempt: Fallback to alternate SMTP port if Resend is not configured
    try:
        alt_port = 465 if smtp_port != 465 else 587
        await aiosmtplib.send(
            message,
            hostname=smtp_host,
            port=alt_port,
            username=smtp_user,
            password=smtp_password,
            use_tls=(alt_port == 465),
            start_tls=(alt_port == 587),
            timeout=8.0,
        )
        logger.info(f"Successfully sent OTP email to {to_email} via fallback SMTP ({smtp_host}:{alt_port})")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email} on both SMTP and Resend fallback: {str(e)}")
        print(f"\n[SMTP Error Fallback] To: {to_email} | OTP: {otp_code} | Error: {e}\n")
        try:
            from app.db.session import AsyncSessionLocal
            from app.services.telemetry import log_system_error
            async with AsyncSessionLocal() as session:
                await log_system_error(
                    db=session,
                    error_type="smtp_delivery_error",
                    severity="warning",
                    source=f"SMTP ({smtp_host})",
                    message=f"Failed to deliver email to {to_email}: {str(e)}",
                    user_email=to_email,
                )
        except Exception:
            pass
        return False


async def send_system_error_alert_email(
    error_type: str,
    severity: str,
    source: str,
    message: str,
    config: Optional[AppConfig] = None,
) -> bool:
    """Send automated system alert email to Administrator when critical AI rate limits, server errors, or quota exhaustion occur."""
    admin_email = settings.FIRST_SUPERUSER_EMAIL or "realbayajitislam@gmail.com"
    subject = f"⚠️ SYSTEM ALERT [{severity.upper()}]: {error_type}"

    smtp_host = (config.smtp_host if config and config.smtp_host else settings.SMTP_HOST) or "smtp.gmail.com"
    smtp_port = int((config.smtp_port if config and config.smtp_port else settings.SMTP_PORT) or 587)
    smtp_user = (config.smtp_user if config and config.smtp_user else settings.SMTP_USER) or ""
    smtp_password = (config.smtp_password if config and config.smtp_password else settings.SMTP_PASSWORD) or ""
    from_email = (config.smtp_from_email if config and config.smtp_from_email else settings.EMAILS_FROM_EMAIL) or "lasharaxai@gmail.com"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{subject}</title>
        <style>
            body {{ font-family: monospace; background-color: #111; color: #eee; padding: 20px; }}
            .card {{ max-width: 600px; margin: 0 auto; background: #1a1a1e; padding: 25px; border-radius: 8px; border: 1px solid #ef4444; }}
            .badge {{ background: #ef4444; color: #fff; padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 12px; }}
            .code {{ background: #000; padding: 12px; border-radius: 6px; color: #f87171; overflow-x: auto; white-space: pre-wrap; font-size: 11px; }}
        </style>
    </head>
    <body>
        <div class="card">
            <h2>⚠️ System Telemetry Alert</h2>
            <p><span class="badge">{severity.upper()}</span> &nbsp; <strong>{error_type}</strong></p>
            <p><strong>Source:</strong> {source}</p>
            <p><strong>Message Details:</strong></p>
            <div class="code">{message}</div>
            <p style="font-size: 11px; color: #888; margin-top: 20px;">Automated telemetry log from Lashara AI Engine.</p>
        </div>
    </body>
    </html>
    """

    if not smtp_password or smtp_password.startswith("YOUR_"):
        logger.info(f"[DEV ALERT SIMULATOR] To: {admin_email} | Subject: {subject} | Details: {message[:100]}")
        return True

    msg = MIMEMultipart("alternative")
    msg["From"] = f"{settings.EMAILS_FROM_NAME} Telemetry <{from_email}>"
    msg["To"] = admin_email
    msg["Subject"] = subject
    msg.attach(MIMEText(html_content, "html"))

    try:
        await aiosmtplib.send(
            msg,
            hostname=smtp_host,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            use_tls=(smtp_port == 465),
            start_tls=(smtp_port != 465),
        )
        logger.info(f"System alert email delivered to {admin_email}")
        return True
    except Exception as exc:
        logger.error(f"Failed to send system alert email to {admin_email}: {exc}")
        return False


async def send_character_approval_email(
    to_email: str,
    character_name: str,
    config: Optional[AppConfig] = None,
) -> bool:
    """Send email notification to user when their custom character is approved by Admin."""
    if is_reserved_or_non_deliverable_email(to_email):
        logger.warning(f"Skipping character approval email to reserved/non-deliverable address: {to_email}")
        return False

    subject = f"🎉 Your AI Companion '{character_name}' Has Been Approved!"
    
    smtp_host = (config.smtp_host if config and config.smtp_host else settings.SMTP_HOST) or "mail.spacemail.com"
    smtp_port = int((config.smtp_port if config and config.smtp_port else settings.SMTP_PORT) or 465)
    smtp_user = (config.smtp_user if config and config.smtp_user else settings.SMTP_USER) or ""
    smtp_password = (config.smtp_password if config and config.smtp_password else settings.SMTP_PASSWORD) or ""
    from_email = (config.smtp_from_email if config and config.smtp_from_email else settings.EMAILS_FROM_EMAIL) or "noreply@bayajitislam.com"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{subject}</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #0f0e17; color: #fffffe; margin: 0; padding: 20px; }}
            .container {{ max-width: 520px; margin: 0 auto; background-color: #16161a; padding: 32px; border-radius: 16px; border: 1px solid #7f5af0; box-shadow: 0 8px 24px rgba(127,90,240,0.15); }}
            .header {{ text-align: center; color: #7f5af0; font-size: 24px; font-weight: bold; margin-bottom: 20px; }}
            .success-badge {{ background-color: rgba(44, 182, 125, 0.2); color: #2cb67d; text-align: center; padding: 12px; border-radius: 10px; font-weight: bold; margin: 20px 0; border: 1px solid #2cb67d; }}
            .footer {{ text-align: center; color: #94a1b2; font-size: 12px; margin-top: 25px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">{settings.EMAILS_FROM_NAME}</div>
            <p>Great news!</p>
            <p>Your custom AI Companion <strong>"{character_name}"</strong> has passed moderation and has been officially approved by our Admin team.</p>
            <div class="success-badge">STATUS: PUBLIC & APPROVED 🌐</div>
            <p>It is now live in the global catalog and visible to all community users on Lashara!</p>
            <div class="footer">&copy; {settings.EMAILS_FROM_NAME}. All rights reserved.</div>
        </div>
    </body>
    </html>
    """

    if not smtp_password or smtp_password.startswith("YOUR_"):
        print("\n=======================================================")
        print(f"[DEV EMAIL SIMULATOR] To: {to_email}")
        print(f"Subject: {subject}")
        print(f"Character Approved: {character_name}")
        print("=======================================================\n")
        logger.info(f"Dev Email Simulator logged approval for {character_name} to {to_email}")
        return True

    msg = MIMEMultipart("alternative")
    msg["From"] = f"{settings.EMAILS_FROM_NAME} <{from_email}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(html_content, "html"))

    try:
        await aiosmtplib.send(
            msg,
            hostname=smtp_host,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            use_tls=(smtp_port == 465),
            start_tls=(smtp_port != 465),
        )
        logger.info(f"Successfully sent character approval email to {to_email}")
        return True
    except Exception as exc:
        logger.error(f"Failed to send character approval email to {to_email}: {exc}")
        return False


async def send_character_rejection_email(
    to_email: str,
    character_name: str,
    rejection_reason: str,
    config: Optional[AppConfig] = None,
) -> bool:
    """Send email notification to user when their custom character is rejected by Admin with reason."""
    if is_reserved_or_non_deliverable_email(to_email):
        logger.warning(f"Skipping character rejection email to reserved/non-deliverable address: {to_email}")
        return False

    subject = f"Update regarding your AI Companion '{character_name}'"
    
    smtp_host = (config.smtp_host if config and config.smtp_host else settings.SMTP_HOST) or "mail.spacemail.com"
    smtp_port = int((config.smtp_port if config and config.smtp_port else settings.SMTP_PORT) or 465)
    smtp_user = (config.smtp_user if config and config.smtp_user else settings.SMTP_USER) or ""
    smtp_password = (config.smtp_password if config and config.smtp_password else settings.SMTP_PASSWORD) or ""
    from_email = (config.smtp_from_email if config and config.smtp_from_email else settings.EMAILS_FROM_EMAIL) or "noreply@bayajitislam.com"

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{subject}</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #0f0e17; color: #fffffe; margin: 0; padding: 20px; }}
            .container {{ max-width: 520px; margin: 0 auto; background-color: #16161a; padding: 32px; border-radius: 16px; border: 1px solid #ef4444; box-shadow: 0 8px 24px rgba(239,68,68,0.15); }}
            .header {{ text-align: center; color: #ef4444; font-size: 24px; font-weight: bold; margin-bottom: 20px; }}
            .reason-box {{ background-color: rgba(239, 68, 68, 0.1); border: 1px dashed #ef4444; padding: 16px; border-radius: 10px; color: #f87171; font-size: 14px; margin: 20px 0; }}
            .footer {{ text-align: center; color: #94a1b2; font-size: 12px; margin-top: 25px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">{settings.EMAILS_FROM_NAME}</div>
            <p>Hello,</p>
            <p>Your custom AI Companion submission <strong>"{character_name}"</strong> was reviewed by our moderation team and could not be approved for public listing at this time.</p>
            <p><strong>Reason provided by Admin:</strong></p>
            <div class="reason-box">{rejection_reason}</div>
            <p>You can create a new companion adhering to our community guidelines or keep private companions active.</p>
            <div class="footer">&copy; {settings.EMAILS_FROM_NAME}. All rights reserved.</div>
        </div>
    </body>
    </html>
    """

    if not smtp_password or smtp_password.startswith("YOUR_"):
        print("\n=======================================================")
        print(f"[DEV EMAIL SIMULATOR] To: {to_email}")
        print(f"Subject: {subject}")
        print(f"Character Rejected: {character_name} | Reason: {rejection_reason}")
        print("=======================================================\n")
        logger.info(f"Dev Email Simulator logged rejection for {character_name} to {to_email}")
        return True

    msg = MIMEMultipart("alternative")
    msg["From"] = f"{settings.EMAILS_FROM_NAME} <{from_email}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(html_content, "html"))

    try:
        await aiosmtplib.send(
            msg,
            hostname=smtp_host,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            use_tls=(smtp_port == 465),
            start_tls=(smtp_port != 465),
        )
        logger.info(f"Successfully sent character rejection email to {to_email}")
        return True
    except Exception as exc:
        logger.error(f"Failed to send character rejection email to {to_email}: {exc}")
        return False


