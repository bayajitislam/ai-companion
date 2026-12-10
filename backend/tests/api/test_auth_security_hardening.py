import uuid
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_otp,
    verify_google_id_token,
)
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.user import User
from app.services.email import (
    _send_via_resend_http,
    is_reserved_or_non_deliverable_email,
    send_character_approval_email,
    send_otp_email as _real_send_otp_email,
)


@pytest.mark.asyncio
async def test_refresh_token_cannot_be_used_as_access_token(client: AsyncClient, db_session):
    """Verify passing a refresh token in Authorization Bearer header is rejected with HTTP 401."""
    user = User(email="ref_as_acc@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    refresh_token = create_refresh_token(subject=user.id)
    headers = {"Authorization": f"Bearer {refresh_token}"}

    res = await client.get("/api/v1/me", headers=headers)
    assert res.status_code == 401
    assert "Invalid token type" in res.json()["detail"]


@pytest.mark.asyncio
async def test_access_token_cannot_be_used_as_refresh_token(client: AsyncClient, db_session):
    """Verify passing an access token to /auth/refresh endpoint is rejected with HTTP 401."""
    user = User(email="acc_as_ref@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    access_token = create_access_token(subject=user.id)

    res = await client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert res.status_code == 401
    assert "Invalid or expired refresh token" in res.json()["detail"]


@pytest.mark.asyncio
async def test_inactive_user_rejected_on_api(client: AsyncClient, db_session):
    """Verify inactive/banned user is rejected on protected API routes."""
    user = User(email="inactive_user@example.com", hashed_password="pw", is_active=False)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    access_token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {access_token}"}

    res = await client.get("/api/v1/me", headers=headers)
    assert res.status_code == 401
    assert "inactive" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_normal_user_cannot_access_admin_endpoints(client: AsyncClient, db_session):
    """Verify normal non-superuser cannot access admin management routes."""
    user = User(email="normal_user@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/admin/users", headers=headers)
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_normal_user_cannot_promote_others_or_grant_vip(client: AsyncClient, db_session):
    """Verify normal user cannot promote another user or grant VIP status."""
    user1 = User(email="user1@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    user2 = User(email="user2@example.com", hashed_password="pw", is_active=True, is_superuser=False)
    db_session.add_all([user1, user2])
    await db_session.commit()
    await db_session.refresh(user1)
    await db_session.refresh(user2)

    token1 = create_access_token(subject=user1.id)
    headers = {"Authorization": f"Bearer {token1}"}

    res_super = await client.put(f"/api/v1/admin/users/{user2.id}/superuser", json={"is_superuser": True}, headers=headers)
    assert res_super.status_code == 403

    res_prem = await client.put(f"/api/v1/admin/users/{user2.id}/premium", json={"is_premium": True}, headers=headers)
    assert res_prem.status_code == 403


@pytest.mark.asyncio
async def test_user_a_cannot_access_user_b_conversation(client: AsyncClient, db_session):
    """Verify User A cannot read User B's conversation messages (IDOR protection)."""
    user_a = User(email="user_a@example.com", hashed_password="pw", is_active=True)
    user_b = User(email="user_b@example.com", hashed_password="pw", is_active=True)
    char = Character(name="Public Waifu", title="T", system_prompt="P", is_public=True)
    db_session.add_all([user_a, user_b, char])
    await db_session.commit()
    await db_session.refresh(user_a)
    await db_session.refresh(user_b)
    await db_session.refresh(char)

    conv_b = Conversation(user_id=user_b.id, character_id=char.id)
    db_session.add(conv_b)
    await db_session.commit()

    token_a = create_access_token(subject=user_a.id)
    headers_a = {"Authorization": f"Bearer {token_a}"}

    res = await client.get(f"/api/v1/conversations/{conv_b.id}/messages", headers=headers_a)
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_otp_expiry_and_single_use(client: AsyncClient, db_session):
    """Verify OTP expires correctly and cannot be reused once consumed."""
    now_utc = datetime.now(timezone.utc)
    user = User(
        email="otp_test@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=False,
        otp_code=hash_otp("123456"),
        otp_expires_at=now_utc - timedelta(minutes=1),  # Expired
    )
    db_session.add(user)
    await db_session.commit()

    # 1. Expired OTP attempt
    res_exp = await client.post("/api/v1/auth/verify-otp", json={"email": "otp_test@example.com", "otp_code": "123456"})
    assert res_exp.status_code == 400
    assert "expired" in res_exp.json()["detail"].lower()

    # 2. Valid OTP attempt
    user.otp_expires_at = now_utc + timedelta(minutes=10)
    await db_session.commit()

    res_ok = await client.post("/api/v1/auth/verify-otp", json={"email": "otp_test@example.com", "otp_code": "123456"})
    assert res_ok.status_code == 200

    # 3. Re-use attempt
    res_reuse = await client.post("/api/v1/auth/verify-otp", json={"email": "otp_test@example.com", "otp_code": "123456"})
    assert res_reuse.status_code == 400


@pytest.mark.asyncio
async def test_anti_enumeration_request_otp_unknown_email(client: AsyncClient):
    """Verify requesting OTP for unregistered email returns HTTP 200 generic message."""
    res = await client.post(
        "/api/v1/auth/request-otp",
        json={"email": "nonexistent_otp_user@example.com"},
    )
    assert res.status_code == 200
    assert res.json() == {"message": "If an account with that email exists, a verification code has been sent."}


@pytest.mark.asyncio
async def test_anti_enumeration_request_otp_existing_email(client: AsyncClient, db_session):
    """Verify requesting OTP for registered email returns identical HTTP 200 generic message."""
    user = User(email="existing_otp_user@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    await db_session.commit()

    res = await client.post(
        "/api/v1/auth/request-otp",
        json={"email": "existing_otp_user@example.com"},
    )
    assert res.status_code == 200
    assert res.json() == {"message": "If an account with that email exists, a verification code has been sent."}


@pytest.mark.asyncio
async def test_anti_enumeration_forgot_password_unknown_email(client: AsyncClient):
    """Verify forgot-password for unregistered email returns HTTP 200 generic message."""
    res = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nonexistent_forgot_user@example.com"},
    )
    assert res.status_code == 200
    assert res.json() == {"message": "If an account with that email exists, a verification code has been sent."}


@pytest.mark.asyncio
async def test_anti_enumeration_forgot_password_existing_email(client: AsyncClient, db_session):
    """Verify forgot-password for registered email returns identical HTTP 200 generic message."""
    user = User(email="existing_forgot_user@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    await db_session.commit()

    res = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "existing_forgot_user@example.com"},
    )
    assert res.status_code == 200
    assert res.json() == {"message": "If an account with that email exists, a verification code has been sent."}


@pytest.mark.asyncio
async def test_otp_request_email_normalization(client: AsyncClient, db_session):
    """Verify email casing and whitespace are normalized during OTP requests."""
    user = User(email="normal_case@example.com", hashed_password="pw", is_active=True)
    db_session.add(user)
    await db_session.commit()

    res = await client.post(
        "/api/v1/auth/request-otp",
        json={"email": "  NORMAL_CASE@EXAMPLE.COM  "},
    )
    assert res.status_code == 200
    assert res.json() == {"message": "If an account with that email exists, a verification code has been sent."}

    await db_session.refresh(user)
    assert user.otp_code is not None


@pytest.mark.asyncio
async def test_subsequent_otp_request_overwrites_previous_otp(client: AsyncClient, db_session):
    """Verify requesting a new OTP invalidates and overwrites the previous OTP code."""
    user = User(email="overwrite_otp@example.com", hashed_password="pw", is_active=True, otp_code=hash_otp("111111"))
    db_session.add(user)
    await db_session.commit()

    res = await client.post(
        "/api/v1/auth/request-otp",
        json={"email": "overwrite_otp@example.com"},
    )
    assert res.status_code == 200
    await db_session.refresh(user)
    assert user.otp_code != hash_otp("111111")


@pytest.mark.asyncio
async def test_email_service_skips_reserved_non_deliverable_domains(monkeypatch):
    """Verify email service never attempts SMTP or Resend delivery for @example.com or RFC reserved domains."""
    from unittest.mock import AsyncMock
    from app.core.config import settings

    assert is_reserved_or_non_deliverable_email("pentest-jin-1796910151@example.com") is True
    assert is_reserved_or_non_deliverable_email("scan@sub.example.org") is True
    assert is_reserved_or_non_deliverable_email("user@invalid.test") is True
    assert is_reserved_or_non_deliverable_email("user@foo.invalid") is True
    assert is_reserved_or_non_deliverable_email("realuser@gmail.com") is False

    monkeypatch.setattr(settings, "SMTP_PASSWORD", "real_smtp_pass")
    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test_123")
    smtp_mock = AsyncMock()
    resend_mock = AsyncMock()
    monkeypatch.setattr("app.services.email.aiosmtplib.send", smtp_mock)
    monkeypatch.setattr("app.services.email.httpx.AsyncClient.post", resend_mock)

    sent_otp = await _real_send_otp_email(to_email="pentest-jin-1796910151@example.com", otp_code="218506")
    sent_resend = await _send_via_resend_http(
        to_email="pentest-jin-1796910151@example.com",
        subject="Test",
        html_content="<p>Test</p>",
    )
    sent_approval = await send_character_approval_email(
        to_email="user@foo.invalid",
        character_name="Aiko",
    )
    assert sent_otp is False
    assert sent_resend is False
    assert sent_approval is False
    smtp_mock.assert_not_awaited()
    resend_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_rejects_reserved_domains_in_production(client: AsyncClient, db_session, monkeypatch):
    """Verify production signup rejects @example.com dummy addresses before DB insert or email send."""
    from sqlalchemy import select
    from app.core.config import settings

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")

    res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "pentest-jin-1796910151@example.com",
            "password": "Password123!",
            "full_name": "Pentest Bot",
        },
    )
    assert res.status_code == 400
    assert "deliverable email" in res.json()["detail"].lower()

    created = (
        await db_session.execute(select(User).where(User.email == "pentest-jin-1796910151@example.com"))
    ).scalar_one_or_none()
    assert created is None


