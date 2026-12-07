"""Automated test suite for Task 10 — AI Provider / Model / Pricing / Cost Architecture."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from app.core.config import settings
from app.models.config import AppConfig
from app.schemas.config import PublicAppConfigResponse
from app.services.ai_gateway import (
    MODEL_PRICING,
    calculate_ai_cost,
    generate_companion_ai_response,
    generate_companion_ai_response_stream,
    normalize_gemini_model,
)


def test_default_production_model_is_gemini_3_1_flash_lite():
    """Verify gemini-3.1-flash-lite is the default model across gateway, models, and schemas."""
    # Gateway normalizer defaults
    assert normalize_gemini_model("") == "gemini-3.1-flash-lite"
    assert normalize_gemini_model(None) == "gemini-3.1-flash-lite"
    assert normalize_gemini_model("gemini-2.5-flash") == "gemini-3.1-flash-lite"
    assert normalize_gemini_model("gemini-3.6-flash") == "gemini-3.1-flash-lite"

    # DB model defaults
    assert AppConfig.__table__.columns["free_user_model"].default.arg == "gemini-3.1-flash-lite"
    assert AppConfig.__table__.columns["vip_user_model"].default.arg == "gemini-3.1-flash-lite"


def test_gemini_3_1_flash_lite_pricing():
    """Verify gemini-3.1-flash-lite has input $0.25 / 1M and output $1.50 / 1M pricing."""
    pricing = MODEL_PRICING.get("gemini-3.1-flash-lite")
    assert pricing is not None
    assert pricing["input_per_m"] == 0.25
    assert pricing["output_per_m"] == 1.50
    assert pricing["input_price_per_1m_tokens"] == 0.25
    assert pricing["output_price_per_1m_tokens"] == 1.50


def test_cost_calculation_for_known_model():
    """Verify cost calculation for 1,000,000 input and 1,000,000 output tokens on gemini-3.1-flash-lite."""
    # 1M input ($0.25) + 1M output ($1.50) = $1.75
    cost = calculate_ai_cost("gemini-3.1-flash-lite", 1_000_000, 1_000_000)
    assert cost == 1.75

    # Small request precision (10 input tokens + 10 output tokens) -> 0.0000025 + 0.000015 = 0.0000175
    small_cost = calculate_ai_cost("gemini-3.1-flash-lite", 10, 10)
    assert small_cost > 0
    assert small_cost == 0.0000175


def test_unknown_model_raises_error_without_silent_default_price():
    """Verify an unknown/unregistered model raises ValueError and fails clearly without silent default pricing."""
    with pytest.raises(ValueError) as exc_info:
        calculate_ai_cost("invalid-unknown-model-xyz", 1000, 1000)
    assert "Unknown or unpriced AI model" in str(exc_info.value)


@pytest.mark.asyncio
async def test_actual_provider_token_usage_preferred():
    """Verify actual provider token usage (response.usage_metadata) is used when available."""
    mock_usage = MagicMock()
    mock_usage.prompt_token_count = 1200
    mock_usage.candidates_token_count = 450

    mock_response = MagicMock()
    mock_response.text = "Hello there!"
    mock_response.usage_metadata = mock_usage

    with patch("app.services.ai_gateway.genai.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_cls.return_value = mock_client

        res = await generate_companion_ai_response(
            provider="gemini",
            model_name="gemini-3.1-flash-lite",
            system_prompt="System prompt",
            character_name="TestChar",
            message_history=[],
            user_message="User test message",
        )

        assert res["input_tokens"] == 1200
        assert res["output_tokens"] == 450
        assert res["tokens_used"] == 1650
        assert res["status"] == "success"
        # 1200 * 0.25 / 1M + 450 * 1.50 / 1M = 0.0003 + 0.000675 = 0.000975
        assert res["cost_usd"] == 0.000975


@pytest.mark.asyncio
async def test_streaming_generation_records_usage_correctly():
    """Verify streaming generation returns usage metrics via usage_out parameter."""
    usage_out = {}
    chunks = []
    async for chunk in generate_companion_ai_response_stream(
        provider="gemini",
        model_name="gemini-3.1-flash-lite",
        system_prompt="System prompt",
        character_name="TestChar",
        message_history=[],
        user_message="Stream test message",
        usage_out=usage_out,
    ):
        chunks.append(chunk)

    assert len(chunks) > 0
    assert usage_out.get("status") == "success"
    assert usage_out.get("model") in ["gemini-3.1-flash-lite", "gemini-3.1-flash-lite (Dev)"]
    assert usage_out.get("input_tokens") > 0
    assert usage_out.get("output_tokens") > 0
    assert usage_out.get("cost_usd") > 0


@pytest.mark.asyncio
async def test_failed_generation_status_recording():
    """Verify failed stream generation sets usage status to 'failed' and does not record a successful cost."""
    usage_out = {}
    with patch("app.services.ai_gateway.settings") as mock_settings:
        mock_settings.ENVIRONMENT = "production"
        mock_settings.GEMINI_API_KEY = ""

        with pytest.raises(RuntimeError):
            async for _ in generate_companion_ai_response_stream(
                provider="gemini",
                model_name="gemini-3.1-flash-lite",
                system_prompt="System prompt",
                character_name="TestChar",
                message_history=[],
                user_message="Fail test message",
                usage_out=usage_out,
            ):
                pass

    assert usage_out.get("status") == "failed"


@pytest.mark.asyncio
async def test_provider_abstraction_remains_intact():
    """Verify AI Provider Gateway routes provider calls abstractly (Gemini vs OpenAI vs DeepSeek)."""
    config_mock = AppConfig(ai_generation_enabled=True, deepseek_api_key="sk-test-deepseek-key")
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "DeepSeek response"}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50},
        }
        mock_post.return_value = mock_response

        res = await generate_companion_ai_response(
            provider="deepseek",
            model_name="deepseek-chat",
            system_prompt="System prompt",
            character_name="TestChar",
            message_history=[],
            user_message="Hello DeepSeek",
            config=config_mock,
        )

        assert res["provider"] == "deepseek"
        assert res["model_used"] == "deepseek-chat"
        assert res["input_tokens"] == 100
        assert res["output_tokens"] == 50
        assert res["status"] == "success"


def test_api_keys_never_exposed_in_public_app_config():
    """Verify API keys are never exposed through PublicAppConfigResponse schemas."""
    config_dict = {
        "id": 1,
        "admob_enabled": True,
        "max_daily_free_messages": 50,
        "free_user_provider": "gemini",
        "free_user_model": "gemini-3.1-flash-lite",
        "vip_user_provider": "gemini",
        "vip_user_model": "gemini-3.1-flash-lite",
        "updated_at": datetime.now(timezone.utc),
    }
    resp = PublicAppConfigResponse(**config_dict)
    assert not hasattr(resp, "gemini_api_key")
    assert not hasattr(resp, "openai_api_key")
    assert not hasattr(resp, "deepseek_api_key")


@pytest.mark.asyncio
async def test_gemini_client_uses_v1beta_and_falls_back_on_404(monkeypatch):
    """Verify Gemini gateway uses v1beta (for -latest/preview models) and falls back cleanly on 404."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")

    mock_usage = MagicMock()
    mock_usage.prompt_token_count = 50
    mock_usage.candidates_token_count = 20

    mock_response = MagicMock()
    mock_response.text = "Fallback reply"
    mock_response.usage_metadata = mock_usage

    attempted_models = []

    def fake_generate_content(*, model, contents, config):
        attempted_models.append(model)
        if model != "gemini-2.5-flash":
            raise Exception(f"404 NOT_FOUND: models/{model} is not found")
        return mock_response

    with patch("app.services.ai_gateway.genai.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = fake_generate_content
        mock_client_cls.return_value = mock_client

        res = await generate_companion_ai_response(
            provider="gemini",
            model_name="gemini-flash-latest",
            system_prompt="System prompt",
            character_name="TestChar",
            message_history=[],
            user_message="Hello",
            custom_api_key="AIzaSyTestKey123",
        )

        mock_client_cls.assert_called_once_with(
            api_key="AIzaSyTestKey123",
            http_options={"api_version": "v1beta"},
        )
        assert attempted_models == [
            "gemini-flash-latest",
            "gemini-3.1-flash-lite",
            "gemini-3.1-flash-lite-preview",
            "gemini-2.5-flash",
        ]
        assert res["model_used"] == "gemini-2.5-flash"
        assert res["content"] == "Fallback reply"


@pytest.mark.asyncio
async def test_gemini_streaming_uses_v1beta_and_falls_back_on_404(monkeypatch):
    """Verify streaming Gemini gateway uses v1beta and falls back on 404."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")

    attempted_models = []

    def fake_generate_content_stream(*, model, contents, config):
        attempted_models.append(model)
        if model != "gemini-2.5-flash-lite":
            raise Exception(f"404 NOT_FOUND: models/{model} is not found")
        chunk = MagicMock()
        chunk.text = "Streamed fallback"
        chunk.usage_metadata = MagicMock(prompt_token_count=40, candidates_token_count=15)
        return iter([chunk])

    usage_out = {}
    with patch("app.services.ai_gateway.genai.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.models.generate_content_stream.side_effect = fake_generate_content_stream
        mock_client_cls.return_value = mock_client

        chunks = []
        async for chunk in generate_companion_ai_response_stream(
            provider="gemini",
            model_name="gemini-flash-latest",
            system_prompt="System prompt",
            character_name="TestChar",
            message_history=[],
            user_message="Hello",
            custom_api_key="AIzaSyTestKey123",
            usage_out=usage_out,
        ):
            chunks.append(chunk)

        mock_client_cls.assert_called_once_with(
            api_key="AIzaSyTestKey123",
            http_options={"api_version": "v1beta"},
        )
        assert chunks == ["Streamed fallback"]
        assert usage_out["model"] == "gemini-2.5-flash-lite"
        assert "gemini-2.5-flash-lite" in attempted_models
