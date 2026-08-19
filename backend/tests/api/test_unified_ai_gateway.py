import pytest
from unittest.mock import patch
from app.models.config import AppConfig
from app.services.ai_gateway import summarize_companion_memory
from app.services.gemini import summarize_conversation_history


@pytest.mark.asyncio
async def test_summarization_routes_through_ai_gateway():
    """Verify memory summarization routes through AI Gateway Service."""
    with patch("app.services.ai_gateway.generate_companion_ai_response") as mock_gateway:
        mock_gateway.return_value = {
            "content": "Unified AI Gateway compressed summary.",
            "tokens_used": 15,
            "input_tokens": 10,
            "output_tokens": 5,
            "model_used": "gemini-3.5-flash",
            "cost_usd": 0.0001,
        }

        res = await summarize_companion_memory(
            character_name="Aiko Unified",
            system_prompt="Test Prompt",
            existing_summary=None,
            messages_to_summarize=[{"sender": "user", "content": "I like anime."}],
        )

        assert res == "Unified AI Gateway compressed summary."
        assert mock_gateway.call_count == 1


@pytest.mark.asyncio
async def test_kill_switch_blocks_memory_summarization():
    """Verify emergency AI kill switch blocks memory summarization in AI Gateway."""
    config = AppConfig(id=1, ai_generation_enabled=False)
    with pytest.raises(RuntimeError) as exc_info:
        await summarize_companion_memory(
            character_name="Aiko",
            system_prompt="Prompt",
            existing_summary=None,
            messages_to_summarize=[{"sender": "user", "content": "Hi"}],
            config=config,
        )
    assert "disabled by system administrator" in str(exc_info.value)


@pytest.mark.asyncio
async def test_admin_model_config_influences_summarization():
    """Verify Admin provider and model settings are passed to AI Gateway during summarization."""
    config = AppConfig(
        id=1,
        ai_generation_enabled=True,
        free_user_provider="openai",
        free_user_model="gpt-4o-mini",
    )
    with patch("app.services.ai_gateway.generate_companion_ai_response") as mock_gateway:
        mock_gateway.return_value = {"content": "GPT-4o summary."}

        res = await summarize_companion_memory(
            character_name="Aiko",
            system_prompt="Prompt",
            existing_summary=None,
            messages_to_summarize=[{"sender": "user", "content": "Hello"}],
            config=config,
        )

        assert res == "GPT-4o summary."
        assert mock_gateway.call_args[1]["provider"] == "openai"
        assert mock_gateway.call_args[1]["model_name"] == "gpt-4o-mini"
