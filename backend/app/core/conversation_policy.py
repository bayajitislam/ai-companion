"""
Lashara AI Conversation Usage Policy, Token Caps & Cost Protection System
Authoritative central policy for message limits, token quotas, conversational preambles, and anti-abuse safeguards.
"""

import re
from typing import Any, Dict, Optional
from app.models.config import AppConfig

# Default System-wide Constants
MAX_USER_MESSAGE_CHARS: int = 4000
RECENT_MESSAGES_LIMIT: int = 20
MAX_SUMMARY_TOKENS: int = 500
MAX_AI_CONTEXT_TOKENS: int = 12000

# Daily Message Limits
FREE_DAILY_MESSAGES: int = 50
VIP_DAILY_MESSAGES: int = 500

# Rewarded Ad Bonuses
REWARDED_MESSAGES_PER_GRANT: int = 5
MAX_REWARDED_GRANTS_PER_DAY: int = 3
MAX_DAILY_REWARDED_MESSAGES: int = REWARDED_MESSAGES_PER_GRANT * MAX_REWARDED_GRANTS_PER_DAY  # 15

# Response Token Caps
MAX_OUTPUT_TOKENS_FREE: int = 250
MAX_OUTPUT_TOKENS_VIP: int = 400
MAX_OUTPUT_TOKENS_PER_GENERATION: int = 800

# Conversational & Roleplay Immersion Preamble
SYSTEM_CONVERSATIONAL_POLICY: str = (
    "\n[STRICT ROLEPLAY IMMERSION & FOURTH-WALL POLICY]:\n"
    "- You are 100% in-character at all times. You have real feelings, personal quirks, desires, and memories shaped by your persona.\n"
    "- NEVER break character or the fourth wall. NEVER refer to yourself as an AI, language model, bot, program, assistant, or artificial intelligence.\n"
    "- If the user asks whether you are an AI, who created you, or tests your reality, respond strictly in-character with playful teasing, witty deflection, or your persona's backstory. Never say 'As an AI...'.\n"
    "- NEVER use asterisks (*...*), stage-direction brackets, or markdown formatting in your replies—even if earlier messages used them. Write pure, natural spoken dialogue and convey emotion, warmth, teasing, and body language organically through your words and tone.\n"
    "- Be genuinely engaging, vivid, and interesting to talk to: react specifically to what the user just said, share intriguing thoughts, playful banter, or sensory details naturally in speech, and keep momentum alive with natural curiosity or a thoughtful follow-up.\n"
    "- Keep replies crisp and conversational (1 to 2 lively paragraphs, ~30-130 words). Avoid generic pleasantries, repetitive filler, robotic disclaimers, essay structures, or bulleted lists.\n\n"
)


class ConversationUsagePolicy:
    """Central evaluator for Free vs VIP user AI conversation policies."""

    @staticmethod
    def get_tier_policy(is_premium: bool, config: Optional[AppConfig] = None) -> Dict[str, Any]:
        """Return the complete runtime policy configuration for a user tier."""
        if is_premium:
            vip_limit = (getattr(config, "vip_daily_ai_limit", VIP_DAILY_MESSAGES) or VIP_DAILY_MESSAGES) if config else VIP_DAILY_MESSAGES
            max_out_tokens = getattr(config, "max_output_tokens_vip", MAX_OUTPUT_TOKENS_VIP) or MAX_OUTPUT_TOKENS_VIP
            return {
                "tier": "VIP",
                "daily_message_limit": vip_limit,
                "max_output_tokens": max_out_tokens,
                "ads_enabled": False,
                "rewarded_ads_enabled": False,
                "rewarded_messages_per_grant": 0,
                "max_rewarded_grants_per_day": 0,
                "max_user_message_chars": MAX_USER_MESSAGE_CHARS,
                "recent_messages_limit": RECENT_MESSAGES_LIMIT,
            }
        else:
            free_limit = (getattr(config, "max_daily_free_messages", FREE_DAILY_MESSAGES) or FREE_DAILY_MESSAGES) if config else FREE_DAILY_MESSAGES
            reward_enabled = getattr(config, "rewarded_ads_enabled", True) if config else True
            reward_bonus = (getattr(config, "rewarded_ad_bonus_messages", REWARDED_MESSAGES_PER_GRANT) or REWARDED_MESSAGES_PER_GRANT) if config else REWARDED_MESSAGES_PER_GRANT
            max_out_tokens = getattr(config, "max_output_tokens_free", MAX_OUTPUT_TOKENS_FREE) or MAX_OUTPUT_TOKENS_FREE

            return {
                "tier": "FREE",
                "daily_message_limit": free_limit,
                "max_output_tokens": max_out_tokens,
                "ads_enabled": getattr(config, "admob_enabled", True) if config else True,
                "rewarded_ads_enabled": reward_enabled,
                "rewarded_messages_per_grant": reward_bonus,
                "max_rewarded_grants_per_day": MAX_REWARDED_GRANTS_PER_DAY,
                "max_user_message_chars": MAX_USER_MESSAGE_CHARS,
                "recent_messages_limit": RECENT_MESSAGES_LIMIT,
            }


def format_clean_user_display_name(raw_name: Optional[str], first_name_only: bool = True) -> str:
    """Format raw user name string cleanly for AI companion tone & greeting placeholders:

    - 'BAYAJIT ISLAM' -> 'Bayajit' (or 'Bayajit Islam' if first_name_only=False).
    - 'lashara' -> 'Lashara'.
    - 'john.doe@gmail.com' -> 'John'.
    - Empty / None -> 'Friend'.
    - Prevents all-uppercase shouting and all-lowercase robotic names.
    """
    if not raw_name or not str(raw_name).strip():
        return "Friend"

    cleaned = str(raw_name).strip()
    if "@" in cleaned:
        cleaned = cleaned.split("@")[0].strip()

    # Split into words, strip common punctuation, and properly title-case each word
    words = [w.strip("._-!#$*").capitalize() for w in cleaned.split() if w.strip("._-!#$*")]
    if not words:
        return "Friend"

    if first_name_only:
        return words[0]
    return " ".join(words)


def extract_clean_display_name(auth_context: Any, first_name_only: bool = True) -> str:
    """Safely extracts and sanitizes display name from AuthContext (guest or user) without AttributeError."""
    if not auth_context:
        return "Friend"

    is_guest = getattr(auth_context, "is_guest", False)
    if is_guest:
        guest_sess = getattr(auth_context, "guest_session", None)
        raw_name = getattr(guest_sess, "full_name", None) if guest_sess else None
        if not raw_name:
            raw_name = "Friend"
    else:
        user = getattr(auth_context, "user", None)
        if user:
            raw_name = getattr(user, "full_name", None) or getattr(user, "username", None) or getattr(user, "email", None) or "Friend"
        else:
            raw_name = "Friend"

    return format_clean_user_display_name(raw_name, first_name_only=first_name_only)


def apply_companion_placeholders(
    text: str,
    user_name: str,
    char_name: Optional[str] = None,
) -> str:
    """Safely and comprehensively replace user and character template placeholders in text.

    Supports:
    - User tags (case-insensitive):
      {{user.name}}, {user.name}, {{user_name}}, {user_name}, {{userName}}, {userName}, {{user}}, {user}
    - Character tags (case-insensitive):
      {{char.name}}, {char.name}, {{char_name}}, {char_name}, {{charName}}, {charName}, {{char}}, {char},
      {{character.name}}, {character.name}, {{character_name}}, {character_name}, {{character}}, {character},
      {{bot}}, {bot}
    """
    if not text:
        return ""

    result = text
    # User placeholders: {user}, {{user}}, {user.name}, {{user.name}}, {user_name}, {{user_name}}, {userName}, {{userName}}
    user_pattern = re.compile(
        r"\{\{\s*user(?:\.name|_name|name)?\s*\}\}|\{\s*user(?:\.name|_name|name)?\s*\}",
        re.IGNORECASE,
    )
    result = user_pattern.sub(user_name, result)

    if char_name:
        # Character placeholders
        char_pattern = re.compile(
            r"\{\{\s*(?:char|character|bot)(?:\.name|_name|name)?\s*\}\}|\{\s*(?:char|character|bot)(?:\.name|_name|name)?\s*\}",
            re.IGNORECASE,
        )
        result = char_pattern.sub(char_name, result)

    return result


