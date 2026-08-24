import pytest
from app.core.config import Settings, settings
from app.services.ai_gateway import generate_companion_ai_response, generate_companion_ai_response_stream


@pytest.mark.asyncio
async def test_ai_gateway_production_safety_blocks_mock_fallbacks(monkeypatch):
    """Verify production safety guard prevents dev mock responses in production environment."""
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    # 1. Non-streaming call in production must raise RuntimeError
    with pytest.raises(RuntimeError) as exc_info:
        await generate_companion_ai_response(
            provider="gemini",
            model_name="gemini-3.5-flash",
            system_prompt="Test prompt",
            character_name="TestChar",
            message_history=[],
            user_message="Hello",
        )
    assert "production environment" in str(exc_info.value)

    # 2. Streaming call in production must raise RuntimeError
    with pytest.raises(RuntimeError) as stream_exc_info:
        async for _ in generate_companion_ai_response_stream(
            provider="gemini",
            model_name="gemini-3.5-flash",
            system_prompt="Test prompt",
            character_name="TestChar",
            message_history=[],
            user_message="Hello",
        ):
            pass
    assert "production environment" in str(stream_exc_info.value)


@pytest.mark.asyncio
async def test_ai_gateway_development_allows_mock_fallbacks(monkeypatch):
    """Verify development environment allows dev mock responses for local testing."""
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")

    res = await generate_companion_ai_response(
        provider="gemini",
        model_name="gemini-3.5-flash",
        system_prompt="Test prompt",
        character_name="TestChar",
        message_history=[],
        user_message="Hello",
    )
    assert "content" in res
    assert "(Dev)" in res["model_used"]

    stream_chunks = []
    async for chunk in generate_companion_ai_response_stream(
        provider="gemini",
        model_name="gemini-3.5-flash",
        system_prompt="Test prompt",
        character_name="TestChar",
        message_history=[],
        user_message="Hello",
    ):
        stream_chunks.append(chunk)
    assert len(stream_chunks) > 0


def test_dev_config_defaults_work():
    """Verify development configuration operates smoothly with local defaults."""
    s = Settings(ENVIRONMENT="development")
    assert s.ENVIRONMENT == "development"


def test_prod_config_fails_when_secret_key_insecure():
    """Verify production mode fails fast if SECRET_KEY is missing or insecure default."""
    with pytest.raises(ValueError) as exc:
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="87a0f7c2d5e4b1a3c6d8e0f2a4b6c8d0e2f4a6b8c0d2e4f6a8b0c2d4e6f8a0b2",
            POSTGRES_PASSWORD="SuperSecurePassword123!",
            FIRST_SUPERUSER_PASSWORD="SuperAdminPassword999!",
        )
    assert "PRODUCTION ERROR" in str(exc.value)
    assert "SECRET_KEY" in str(exc.value)


def test_prod_config_fails_when_postgres_password_insecure():
    """Verify production mode fails fast if POSTGRES_PASSWORD is default or weak."""
    with pytest.raises(ValueError) as exc:
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a_very_long_and_secure_random_production_secret_key_12345",
            POSTGRES_PASSWORD="change_me",
            FIRST_SUPERUSER_PASSWORD="SuperAdminPassword999!",
            DATABASE_URL="",
        )
    assert "PRODUCTION ERROR" in str(exc.value)
    assert "POSTGRES_PASSWORD" in str(exc.value)


def test_prod_config_fails_when_superuser_password_insecure():
    """Verify production mode fails fast if FIRST_SUPERUSER_PASSWORD is default or weak."""
    with pytest.raises(ValueError) as exc:
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a_very_long_and_secure_random_production_secret_key_12345",
            POSTGRES_PASSWORD="SuperSecurePassword123!",
            FIRST_SUPERUSER_PASSWORD="AdminPassword123!",
        )
    assert "PRODUCTION ERROR" in str(exc.value)
    assert "FIRST_SUPERUSER_PASSWORD" in str(exc.value)


def test_prod_config_succeeds_with_valid_secrets():
    """Verify production mode initializes successfully when explicit valid secrets are provided."""
    s = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="a_very_long_and_secure_random_production_secret_key_12345",
        POSTGRES_PASSWORD="SuperSecurePassword123!",
        FIRST_SUPERUSER_PASSWORD="SuperAdminPassword999!",
        REVENUECAT_WEBHOOK_SECRET="super_secret_webhook_key_123",
    )
    assert s.ENVIRONMENT == "production"


@pytest.mark.asyncio
async def test_public_config_endpoint_omits_secrets(client: AsyncClient):
    """Verify public remote config endpoint never exposes sensitive credentials."""
    res = await client.get("/api/v1/config")
    assert res.status_code == 200
    data = res.json()
    assert "secret_key" not in data
    assert "postgres_password" not in data
    assert "smtp_password" not in data
    assert "gemini_api_key" not in data

