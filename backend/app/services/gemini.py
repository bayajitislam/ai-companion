import logging
from typing import Any, AsyncGenerator, Dict, List, Optional
from app.models.config import AppConfig
from app.services.ai_gateway import (
    generate_companion_ai_response,
    generate_companion_ai_response_stream,
    summarize_companion_memory,
)

logger = logging.getLogger("app.services.gemini")


def summarize_conversation_history(
    character_name: str,
    system_prompt: str,
    existing_summary: Optional[str],
    messages_to_summarize: List[Dict[str, str]],
    config: Optional[AppConfig] = None,
) -> str:
    """Delegates conversation summarization to the unified AI Gateway Service."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
        # If running in event loop, create task or execute coroutine safely
        future = asyncio.run_coroutine_threadsafe(
            summarize_companion_memory(
                character_name=character_name,
                system_prompt=system_prompt,
                existing_summary=existing_summary,
                messages_to_summarize=messages_to_summarize,
                config=config,
            ),
            loop,
        )
        return future.result()
    except RuntimeError:
        return asyncio.run(
            summarize_companion_memory(
                character_name=character_name,
                system_prompt=system_prompt,
                existing_summary=existing_summary,
                messages_to_summarize=messages_to_summarize,
                config=config,
            )
        )


def generate_companion_response(
    system_prompt: str,
    character_name: str,
    message_history: List[Dict[str, str]],
    user_message: str,
    memory_summary: Optional[str] = None,
) -> Dict[str, Any]:
    """Delegates companion response generation to unified AI Gateway Service."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
        future = asyncio.run_coroutine_threadsafe(
            generate_companion_ai_response(
                provider="gemini",
                model_name="gemini-3.1-flash-lite",
                system_prompt=system_prompt,
                character_name=character_name,
                message_history=message_history,
                user_message=user_message,
                memory_summary=memory_summary,
            ),
            loop,
        )
        return future.result()
    except RuntimeError:
        return asyncio.run(
            generate_companion_ai_response(
                provider="gemini",
                model_name="gemini-3.1-flash-lite",
                system_prompt=system_prompt,
                character_name=character_name,
                message_history=message_history,
                user_message=user_message,
                memory_summary=memory_summary,
            )
        )


async def generate_companion_response_stream(
    system_prompt: str,
    character_name: str,
    message_history: List[Dict[str, str]],
    user_message: str,
    memory_summary: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """Delegates streaming response generation to unified AI Gateway Service."""
    async for chunk in generate_companion_ai_response_stream(
        provider="gemini",
        model_name="gemini-3.1-flash-lite",
        system_prompt=system_prompt,
        character_name=character_name,
        message_history=message_history,
        user_message=user_message,
        memory_summary=memory_summary,
    ):
        yield chunk
