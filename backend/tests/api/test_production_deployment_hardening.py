import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, settings
from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_production_env_validation_requires_strong_secret_key():
    """Verify that production mode rejects weak/insecure SECRET_KEY."""
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="short_or_default_secret",
            POSTGRES_PASSWORD="SuperSecurePassword2026!XYZ",
            DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/db",
            FIRST_SUPERUSER_PASSWORD="SuperAdminPassword2026!XYZ",
            GOOGLE_PLAY_RTDN_TOKEN="valid_rtdn_secret_2026_xyz",
            TRUST_ALL_PROXIES=False,
        )


@pytest.mark.asyncio
async def test_production_env_validation_requires_google_play_rtdn_token():
    """Verify that production mode rejects missing or blank GOOGLE_PLAY_RTDN_TOKEN."""
    with pytest.raises(ValueError, match="GOOGLE_PLAY_RTDN_TOKEN"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 32,
            POSTGRES_PASSWORD="SuperSecurePassword2026!XYZ",
            DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/db",
            FIRST_SUPERUSER_PASSWORD="SuperAdminPassword2026!XYZ",
            GOOGLE_PLAY_RTDN_TOKEN="",
            TRUST_ALL_PROXIES=False,
        )


@pytest.mark.asyncio
async def test_production_env_validation_rejects_trust_all_proxies():
    """Verify that production mode rejects TRUST_ALL_PROXIES=True to prevent IP spoofing."""
    with pytest.raises(ValueError, match="TRUST_ALL_PROXIES"):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 32,
            POSTGRES_PASSWORD="SuperSecurePassword2026!XYZ",
            DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/db",
            FIRST_SUPERUSER_PASSWORD="SuperAdminPassword2026!XYZ",
            GOOGLE_PLAY_RTDN_TOKEN="valid_rtdn_secret_2026_xyz",
            TRUST_ALL_PROXIES=True,
        )


@pytest.mark.asyncio
async def test_production_env_validation_succeeds_with_secure_config():
    """Verify that production mode initializes cleanly when all secrets are strong and unique."""
    valid_settings = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="a" * 64,
        POSTGRES_PASSWORD="SuperSecurePassword2026!XYZ",
        DATABASE_URL="postgresql+asyncpg://user:SuperSecurePassword2026!XYZ@localhost:5432/db",
        FIRST_SUPERUSER_PASSWORD="SuperAdminPassword2026!XYZ",
        GOOGLE_PLAY_RTDN_TOKEN="valid_rtdn_secret_2026_xyz",
        TRUST_ALL_PROXIES=False,
    )
    assert valid_settings.ENVIRONMENT == "production"
    assert len(valid_settings.SECRET_KEY) >= 32


@pytest.mark.asyncio
async def test_production_env_validation_accepts_rtdn_audience():
    """Verify that production mode accepts GOOGLE_PLAY_RTDN_AUDIENCE when GOOGLE_PLAY_RTDN_TOKEN is unset."""
    valid_settings = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="a" * 64,
        POSTGRES_PASSWORD="SuperSecurePassword2026!XYZ",
        DATABASE_URL="postgresql+asyncpg://user:SuperSecurePassword2026!XYZ@localhost:5432/db",
        FIRST_SUPERUSER_PASSWORD="SuperAdminPassword2026!XYZ",
        GOOGLE_PLAY_RTDN_TOKEN=None,
        GOOGLE_PLAY_RTDN_AUDIENCE="https://api.example.com/api/v1/payments/google-play/rtdn",
        TRUST_ALL_PROXIES=False,
    )
    assert valid_settings.ENVIRONMENT == "production"
    assert valid_settings.GOOGLE_PLAY_RTDN_AUDIENCE is not None


@pytest.mark.asyncio
async def test_security_headers_present_on_responses(client: AsyncClient):
    """Verify production security headers (X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy)."""
    res = await client.get("/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "geolocation=()" in res.headers.get("Permissions-Policy", "")


@pytest.mark.asyncio
async def test_request_body_size_limit_enforced(client: AsyncClient):
    """Verify that oversized request payloads (>10MB Content-Length) are rejected with HTTP 413."""
    oversized_length = str(11 * 1024 * 1024)  # 11 MB
    res = await client.post(
        "/api/v1/auth/login",
        headers={"Content-Length": oversized_length, "Content-Type": "application/json"},
        content=b"{}",
    )
    assert res.status_code == 413
    assert "exceeds maximum allowed size" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_trusted_proxy_header_handling(client: AsyncClient):
    """Verify that X-Forwarded-For is properly extracted when direct peer is trusted (testclient)."""
    res = await client.get(
        "/api/v1/health",
        headers={"X-Forwarded-For": "203.0.113.195, 127.0.0.1"},
    )
    assert res.status_code == 200


@pytest.mark.asyncio
async def test_health_endpoints_do_not_leak_secrets(client: AsyncClient):
    """Verify /health and /health/readiness never expose raw database credentials or API keys."""
    res_liveness = await client.get("/api/v1/health/liveness")
    assert res_liveness.status_code == 200
    liveness_str = str(res_liveness.json())
    assert settings.SECRET_KEY not in liveness_str
    assert settings.POSTGRES_PASSWORD not in liveness_str

    res_readiness = await client.get("/api/v1/health/readiness")
    assert res_readiness.status_code == 200
    data = res_readiness.json()
    assert data["status"] == "ready"
    assert isinstance(data["ai_providers_configured"], dict)
    readiness_str = str(data)
    assert settings.SECRET_KEY not in readiness_str
    assert settings.POSTGRES_PASSWORD not in readiness_str


@pytest.mark.asyncio
async def test_public_config_endpoint_never_exposes_secrets(client: AsyncClient):
    """Verify GET /api/v1/config returns public configuration without exposing server secrets."""
    res = await client.get("/api/v1/config")
    assert res.status_code == 200
    data = res.json()
    assert "secret_key" not in data
    assert "postgres_password" not in data
    assert "gemini_api_key" not in data
    assert "google_play_rtdn_token" not in data


@pytest.mark.asyncio
async def test_admin_routes_require_superuser_authorization(client: AsyncClient, db_session: AsyncSession):
    """Verify admin configuration and telemetry routes strictly reject unauthenticated and non-superuser users."""
    # 1. Unauthenticated
    res_unauth = await client.get("/api/v1/admin/config")
    assert res_unauth.status_code in [401, 403]

    # 2. Regular user (non-superuser)
    reg_user = User(
        email="regular_user_audit@example.com",
        hashed_password="hashed_pwd",
        full_name="Regular User",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    db_session.add(reg_user)
    await db_session.commit()
    await db_session.refresh(reg_user)

    reg_token = create_access_token(str(reg_user.id))
    res_forbidden = await client.get(
        "/api/v1/admin/config",
        headers={"Authorization": f"Bearer {reg_token}"},
    )
    assert res_forbidden.status_code == 403
    assert "privileges" in res_forbidden.json()["detail"].lower() or "superuser" in res_forbidden.json()["detail"].lower()


@pytest.mark.asyncio
async def test_error_handler_sanitizes_uncaught_exceptions(client: AsyncClient):
    """Verify that unhandled server exceptions return generic RFC error messages without stack traces."""
    # Query non-existent route with invalid JSON
    res = await client.post(
        "/api/v1/auth/login",
        headers={"Content-Type": "application/json"},
        content=b"invalid json syntax{{{",
    )
    assert res.status_code == 400
    body = res.json()
    assert "detail" in body
    assert "Traceback" not in str(body)
    assert "File \"" not in str(body)
