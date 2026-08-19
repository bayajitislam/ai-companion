import asyncio
import logging
from typing import Any, AsyncGenerator, Dict, List, Optional
from google import genai
from google.genai import types

from app.core.config import settings

logger = logging.getLogger("app.services.gemini")


def summarize_conversation_history(
    character_name: str,
    system_prompt: str,
    existing_summary: Optional[str],
    messages_to_summarize: List[Dict[str, str]],
) -> str:
    """Summarize recent conversation history into a concise long-term memory update block."""
    api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""

    formatted_dialog = "\n".join(
        [f"{m['sender'].upper()}: {m['content']}" for m in messages_to_summarize]
    )

    prompt = (
        f"You are a long-term memory compression engine for an AI companion named {character_name}.\n"
        f"Character Persona: {system_prompt}\n"
    )
    if existing_summary:
        prompt += f"Existing Long-Term Memory Summary:\n{existing_summary}\n\n"

    prompt += (
        f"New Conversation Chunk To Compress:\n{formatted_dialog}\n\n"
        f"TASK: Write a concise 2-3 sentence updated memory summary capturing user facts (name, hobbies, preferences, topics discussed) and relationship context. Keep it factual and brief."
    )

    if api_key and not api_key.startswith("YOUR_GEMINI"):
        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=prompt,
            )
            if response.text:
                return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini Summarization API Failed: {e}. Using dev simulator.")

    if settings.ENVIRONMENT.lower() in ["production", "prod"]:
        raise RuntimeError("Gemini Summarization API failed or unconfigured in production environment.")

    # Local Dev Simulator Memory Summarizer Fallback
    topics = [m["content"][:20] for m in messages_to_summarize if m["sender"] == "user"]
    topic_str = ", ".join(topics[:3]) if topics else "general chat"
    
    dev_summary = (
        f"User enjoys talking with {character_name} about {topic_str}. "
        f"They share a warm relationship and continue exploring shared interests together."
    )
    if existing_summary:
        dev_summary = f"{existing_summary} User recently discussed {topic_str}."

    return dev_summary


def generate_companion_response(
    system_prompt: str,
    character_name: str,
    message_history: List[Dict[str, str]],
    user_message: str,
    memory_summary: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate a full AI companion response using Google Gemini API or dev mock fallback."""
    api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""

    instruction = f"You are roleplaying as {character_name}. {system_prompt}"
    if memory_summary:
        instruction += f"\n\n[COMPANION LONG-TERM MEMORY OF USER & PAST CHATS]:\n{memory_summary}"

    if api_key and not api_key.startswith("YOUR_GEMINI"):
        try:
            client = genai.Client(api_key=api_key)

            contents = []
            for msg in message_history:
                role = "user" if msg["sender"] == "user" else "model"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_message)]))

            config = types.GenerateContentConfig(
                system_instruction=instruction,
                temperature=0.7,
            )

            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=contents,
                config=config,
            )

            tokens_used = 0
            if response.usage_metadata:
                tokens_used = (
                    response.usage_metadata.prompt_token_count
                    + response.usage_metadata.candidates_token_count
                )

            return {
                "content": response.text.strip(),
                "tokens_used": tokens_used,
            }
        except Exception as e:
            logger.error(f"Gemini API Call Failed: {e}. Falling back to dev responder.")

    if settings.ENVIRONMENT.lower() in ["production", "prod"]:
        raise RuntimeError("Gemini API call failed or unconfigured in production environment.")

    # Local Dev Simulator Fallback
    print(f"\n🤖 [GEMINI AI SERVICE SIMULATOR] Character: {character_name}")
    print(f"🤖 User Message: '{user_message}'")
    if memory_summary:
        print(f"🧠 Long-Term Memory Summary: {memory_summary}")
    
    dev_response = f"I'm {character_name}! I heard you say: '{user_message}'. That's really fascinating! Tell me more about what you're thinking."
    estimated_tokens = (len(user_message) + len(dev_response)) // 4

    return {
        "content": dev_response,
        "tokens_used": estimated_tokens,
    }


async def generate_companion_response_stream(
    system_prompt: str,
    character_name: str,
    message_history: List[Dict[str, str]],
    user_message: str,
    memory_summary: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """Yield AI companion response chunks token-by-token using Gemini API or dev simulator."""
    api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""

    instruction = f"You are roleplaying as {character_name}. {system_prompt}"
    if memory_summary:
        instruction += f"\n\n[COMPANION LONG-TERM MEMORY OF USER & PAST CHATS]:\n{memory_summary}"

    if api_key and not api_key.startswith("YOUR_GEMINI"):
        try:
            client = genai.Client(api_key=api_key)

            contents = []
            for msg in message_history:
                role = "user" if msg["sender"] == "user" else "model"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_message)]))

            config = types.GenerateContentConfig(
                system_instruction=instruction,
                temperature=0.7,
            )

            response_stream = client.models.generate_content_stream(
                model="gemini-3.5-flash",
                contents=contents,
                config=config,
            )

            for chunk in response_stream:
                if chunk.text:
                    yield chunk.text
            return
        except Exception as e:
            logger.error(f"Gemini Streaming API Failed: {e}. Falling back to dev stream simulator.")

    if settings.ENVIRONMENT.lower() in ["production", "prod"]:
        raise RuntimeError("Gemini streaming API call failed or unconfigured in production environment.")

    # Local Dev Stream Simulator Fallback
    dev_words = [
        f"I'm {character_name}! ",
        "I heard you say: ",
        f"'{user_message}'. ",
        "That's really fascinating! ",
        "Tell me more about what you're thinking.",
    ]

    for word in dev_words:
        await asyncio.sleep(0.05)
        yield word
