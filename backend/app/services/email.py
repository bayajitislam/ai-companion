import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional
import aiosmtplib

from app.core.config import settings
from app.models.config import AppConfig

logger = logging.getLogger("app.services.email")


async def send_otp_email(
    to_email: str,
    otp_code: str,
    subject: str = "Your Verification Code",
    config: Optional[AppConfig] = None,
) -> bool:
    """Send OTP email via dynamic SMTP configuration or fallback to dev console logger."""
    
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

    # If SMTP password is not set or placeholder, log to console for easy local development
    if not smtp_password or smtp_password.startswith("YOUR_SPACESHIP"):
        print("\n=======================================================")
        print(f"[DEV EMAIL SIMULATOR] To: {to_email}")
        print(f"Subject: {subject}")
        print(f"OTP Code: {otp_code}")
        print("=======================================================\n")
        logger.info(f"Dev Email Simulator logged OTP {otp_code} for {to_email}")
        return True

    # Send actual SMTP email
    message = MIMEMultipart("alternative")
    message["From"] = f"{settings.EMAILS_FROM_NAME} <{from_email}>"
    message["To"] = to_email
    message["Subject"] = subject
    message.attach(MIMEText(html_content, "html"))

    use_tls = (smtp_port == 465)
    start_tls = (smtp_port != 465)

    try:
        await aiosmtplib.send(
            message,
            hostname=smtp_host,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            use_tls=use_tls,
            start_tls=start_tls,
        )
        logger.info(f"Successfully sent OTP email to {to_email} via SMTP ({smtp_host}:{smtp_port})")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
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


