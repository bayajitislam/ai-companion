import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "SecretPassword123",
            "full_name": "Jane Doe",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "message" in data
    assert "verification" in data["message"]


@pytest.mark.asyncio
async def test_register_user_password_too_short(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "short_pwd@example.com",
            "password": "short",
            "full_name": "Short Pwd User",
        },
    )
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data
    assert "at least 8 characters" in data["detail"]



@pytest.mark.asyncio
async def test_register_duplicate_unverified_resends_otp(client: AsyncClient, db_session: AsyncSession):
    payload = {
        "email": "duplicate@example.com",
        "password": "SecretPassword123",
        "full_name": "First User",
    }
    response1 = await client.post("/api/v1/auth/register", json=payload)
    assert response1.status_code == 201

    # Unverified re-register resends code and succeeds
    response2 = await client.post("/api/v1/auth/register", json=payload)
    assert response2.status_code == 201

    # Verify user in DB
    result = await db_session.execute(select(User).where(User.email == "duplicate@example.com"))
    user = result.scalar_one()
    user.is_verified = True
    await db_session.commit()

    # Once verified, re-register returns 400
    response3 = await client.post("/api/v1/auth/register", json=payload)
    assert response3.status_code == 400
    assert response3.json()["detail"] == "A user with this email already exists."


@pytest.mark.asyncio
async def test_register_disposable_email_rejected(client: AsyncClient):
    payload = {
        "email": "hacker@tempmail.com",
        "password": "SecretPassword123",
        "full_name": "Temp User",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422 or response.status_code == 400


@pytest.mark.asyncio
async def test_unverified_login_blocked(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "unverified@example.com",
            "password": "MyPassword123",
            "full_name": "Unverified User",
        },
    )

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "unverified@example.com", "password": "MyPassword123"},
    )
    assert response.status_code == 400
    assert "activate your account" in response.json()["detail"]


@pytest.mark.asyncio
async def test_login_returns_refresh_token(client: AsyncClient, db_session: AsyncSession):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "password": "MyPassword123",
            "full_name": "Login User",
        },
    )
    result = await db_session.execute(select(User).where(User.email == "login@example.com"))
    user = result.scalar_one()
    user.is_verified = True
    await db_session.commit()

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "MyPassword123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_refresh_token_flow(client: AsyncClient, db_session: AsyncSession):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "Password123",
            "full_name": "Refresh User",
        },
    )
    result = await db_session.execute(select(User).where(User.email == "refresh@example.com"))
    user = result.scalar_one()
    user.is_verified = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "refresh@example.com", "password": "Password123"},
    )
    refresh_token = login_res.json()["refresh_token"]

    refresh_res = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_res.status_code == 200
    data = refresh_res.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_otp_request_and_verification(client: AsyncClient):
    # Register user
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "otp@example.com",
            "password": "Password123",
            "full_name": "OTP User",
        },
    )

    # Request OTP
    req_res = await client.post(
        "/api/v1/auth/request-otp",
        json={"email": "otp@example.com"},
    )
    assert req_res.status_code == 200

    # Verify OTP invalid code
    bad_verify = await client.post(
        "/api/v1/auth/verify-otp",
        json={"email": "otp@example.com", "otp_code": "000000"},
    )
    assert bad_verify.status_code == 400


@pytest.mark.asyncio
async def test_forgot_and_reset_password_flow(client: AsyncClient, db_session: AsyncSession):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "reset@example.com",
            "password": "OldPassword123",
            "full_name": "Reset User",
        },
    )
    result = await db_session.execute(select(User).where(User.email == "reset@example.com"))
    user = result.scalar_one()
    user.is_verified = True
    await db_session.commit()

    # Request reset
    req_res = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "reset@example.com"},
    )
    assert req_res.status_code == 200

    # Test old password still works until reset
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "OldPassword123"},
    )
    assert login_res.status_code == 200


@pytest.mark.asyncio
async def test_get_current_user_profile(client: AsyncClient, db_session: AsyncSession):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@example.com",
            "password": "Password123",
            "full_name": "Profile User",
        },
    )
    result = await db_session.execute(select(User).where(User.email == "profile@example.com"))
    user = result.scalar_one()
    user.is_verified = True
    await db_session.commit()

    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "profile@example.com", "password": "Password123"},
    )
    token = login_res.json()["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "profile@example.com"
    assert data["full_name"] == "Profile User"


@pytest.mark.asyncio
async def test_get_profile_unauthenticated(client: AsyncClient):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401
