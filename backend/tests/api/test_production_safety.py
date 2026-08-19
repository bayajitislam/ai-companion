import pytest
from app.core.config import settings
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
