import pytest
from httpx import AsyncClient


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
    assert data["email"] == "user@example.com"
    assert data["full_name"] == "Jane Doe"
    assert data["is_verified"] is False
    assert "id" in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = {
        "email": "duplicate@example.com",
        "password": "SecretPassword123",
        "full_name": "First User",
    }
    response1 = await client.post("/api/v1/auth/register", json=payload)
    assert response1.status_code == 201

    response2 = await client.post("/api/v1/auth/register", json=payload)
    assert response2.status_code == 400
    assert response2.json()["detail"] == "A user with this email already exists."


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
async def test_login_returns_refresh_token(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "password": "MyPassword123",
            "full_name": "Login User",
        },
    )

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
async def test_refresh_token_flow(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "Password123",
            "full_name": "Refresh User",
        },
    )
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

    # Get user to extract simulated OTP
    # Verify OTP invalid code
    bad_verify = await client.post(
        "/api/v1/auth/verify-otp",
        json={"email": "otp@example.com", "otp_code": "000000"},
    )
    assert bad_verify.status_code == 400


@pytest.mark.asyncio
async def test_forgot_and_reset_password_flow(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "reset@example.com",
            "password": "OldPassword123",
            "full_name": "Reset User",
        },
    )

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
async def test_get_current_user_profile(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@example.com",
            "password": "Password123",
            "full_name": "Profile User",
        },
    )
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
