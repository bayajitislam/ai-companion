"""Authoritative central service for REST and WebSocket conversation response generation."""
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AuthContext
from app.core.ai_rate_limit import GenerationRateLimiter
from app.core.character_access import CharacterAccessPolicy
from app.core.concurrency import GenerationConcurrencyManager
from app.core.conversation_policy import (
    ConversationUsagePolicy,
    MAX_USER_MESSAGE_CHARS,
    RECENT_MESSAGES_LIMIT,
    apply_companion_placeholders,
    extract_clean_display_name,
    format_clean_user_display_name,
)
from app.core.quota import check_global_ai_capacity, enforce_user_daily_quota
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.message import Message
from app.models.user import User
from app.models.ai_key import AIKeyConfig
from app.services.ai_gateway import (
    generate_companion_ai_response,
    generate_companion_ai_response_stream,
)
from app.services.telemetry import log_system_error, normalize_ai_user_error


async def _record_generation_failure_telemetry(
    db: AsyncSession,
    auth_context: AuthContext,
    err: Exception,
    source: str,
) -> None:
    """Persist AI generation failure to Admin Telemetry (SystemErrorLog) if not already recorded."""
    if getattr(err, "_telemetry_logged", False):
        return
    try:
        err_str = str(err)
        user_email = auth_context.user.email if (not auth_context.is_guest and auth_context.user) else None
        await log_system_error(
            db=db,
            error_type="ai_quota_exceeded" if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str else "ai_provider_error",
            severity="critical",
            source=source,
            message=f"AI generation error: {err_str}",
            user_email=user_email,
        )
        await db.commit()
        setattr(err, "_telemetry_logged", True)
    except Exception:
        pass


async def _resolve_tier_ai_config(
    db: AsyncSession, is_vip: bool, config: Optional[AppConfig]
) -> tuple[str, str, Optional[str], Optional[float], Optional[float]]:
    """Resolve dynamic AIKeyConfig provider, model, decrypted API key, and custom pricing overrides."""
    key_id = (config.vip_ai_key_id if is_vip else config.free_ai_key_id) if config else None
    if key_id and db:
        res = await db.execute(
            select(AIKeyConfig).where(AIKeyConfig.id == key_id, AIKeyConfig.is_active == True)
        )
        key_cfg = res.scalar_one_or_none()
        if key_cfg and key_cfg.api_key:
            return (
                key_cfg.provider,
                key_cfg.model_name,
                key_cfg.api_key,
                key_cfg.input_price_per_1m,
                key_cfg.output_price_per_1m,
            )

    # Fallback to static AppConfig & server-side .env
    if is_vip:
        p = (config.vip_user_provider if config else "gemini") or "gemini"
        m = (config.vip_user_model if config else "gemini-3.1-flash-lite") or "gemini-3.1-flash-lite"
    else:
        p = (config.free_user_provider if config else "gemini") or "gemini"
        m = (config.free_user_model if config else "gemini-3.1-flash-lite") or "gemini-3.1-flash-lite"
    return p, m, None, None, None
from app.services.gemini import summarize_conversation_history

logger = logging.getLogger("app.services.conversation_generation")


class GenerationResult:
    """Container for unary generation results including ad eligibility metadata."""
    def __init__(
        self,
        assistant_message: Message,
        show_interstitial_ad: bool = False,
        ad_unit_id: str = "",
    ):
        self.assistant_message = assistant_message
        self.show_interstitial_ad = show_interstitial_ad
        self.ad_unit_id = ad_unit_id


class ConversationGenerationService:
    """Authoritative service executing the complete business lifecycle for conversation generation."""

    @staticmethod
    async def generate_response(
        db: AsyncSession,
        auth_context: AuthContext,
        conversation_id: uuid.UUID,
        user_message_text: str,
        idempotency_key: Optional[str] = None,
        config: Optional[AppConfig] = None,
    ) -> GenerationResult:
        """Execute complete unary response generation lifecycle (REST POST /messages)."""
        user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id

        # 0. Generate Server-Side Generation Correlation ID
        gen_id = uuid.uuid4()
        logger.info(f"generation_started generation_id={gen_id} conversation_id={conversation_id} user_id={user_id_val}")

        # 1. Ownership & Conversation Validation
        result = await db.execute(
            select(Conversation)
            .options(selectinload(Conversation.character))
            .where(Conversation.id == conversation_id, Conversation.user_id == user_id_val)
        )
        conv = result.scalar_one_or_none()
        if not conv:
            logger.warning(f"generation_failed generation_id={gen_id} reason=conversation_not_found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )
        if not conv.character or not conv.character.is_active:
            logger.warning(f"generation_failed generation_id={gen_id} reason=companion_deleted")
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="This companion has been deleted and cannot receive new messages.",
                headers={"X-Error-Code": "COMPANION_DELETED"},
            )

        # 2. Character Access Policy Enforcement
        if auth_context.is_guest:
            if not conv.character.is_featured and conv.character.access_level != "GUEST_ALLOWED":
                logger.warning(f"generation_failed generation_id={gen_id} reason=guest_registration_required")
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Registration required to chat with this character.",
                    headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
                )
        else:
            eval_res = CharacterAccessPolicy.evaluate(conv.character, user=auth_context.user)
            if not eval_res["allowed"]:
                logger.warning(f"generation_failed generation_id={gen_id} reason={eval_res['access_code']}")
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=eval_res["reason"],
                )

        # 3. Input Message Length Protection
        user_content_clean = user_message_text.strip()
        if len(user_content_clean) > MAX_USER_MESSAGE_CHARS:
            logger.warning(f"generation_failed generation_id={gen_id} reason=message_too_long")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Your message is too long ({len(user_content_clean)} characters). Maximum allowed is {MAX_USER_MESSAGE_CHARS} characters.",
                headers={"X-Error-Code": "MESSAGE_TOO_LONG"},
            )

        # 4. Emergency Kill Switch & Global Platform Capacity Check
        if config and not config.ai_generation_enabled:
            logger.warning(f"generation_failed generation_id={gen_id} reason=ai_generation_disabled")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI generation is temporarily paused by system admin.",
            )
        if config:
            await check_global_ai_capacity(db, config)

        # 5. Idempotency Check (Client Retry Protection)
        if idempotency_key:
            existing_user_msg = (
                await db.execute(
                    select(Message).where(
                        Message.conversation_id == conv.id,
                        Message.idempotency_key == idempotency_key,
                        Message.sender == "user",
                    )
                )
            ).scalar_one_or_none()

            if existing_user_msg:
                existing_assistant_msg = (
                    await db.execute(
                        select(Message)
                        .where(
                            Message.conversation_id == conv.id,
                            Message.created_at >= existing_user_msg.created_at,
                            Message.sender == "assistant",
                        )
                        .order_by(Message.created_at.asc())
                    )
                ).scalars().first()

                if existing_assistant_msg:
                    logger.info(f"generation_idempotent_hit generation_id={gen_id} idempotency_key={idempotency_key}")
                    return GenerationResult(assistant_message=existing_assistant_msg)

        # 6. Short-Term Sliding-Window Rate Limit Check (5 attempts / 60s for auth, 3 attempts / 60s for guest)
        rate_entity_key = f"guest:{user_id_val}" if auth_context.is_guest else f"user:{user_id_val}"
        max_rate_attempts = 3 if auth_context.is_guest else 5
        allowed, retry_after = await GenerationRateLimiter.check_and_record(rate_entity_key, max_rate_attempts, 60)
        if not allowed:
            logger.warning(f"generation_failed generation_id={gen_id} reason=rate_limit_exceeded retry_after={retry_after}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Maximum allowed is {max_rate_attempts} requests per 60 seconds.",
                headers={
                    "X-Error-Code": "AI_RATE_LIMITED",
                    "Retry-After": str(retry_after),
                },
            )

        # 7. Active Concurrency Check (Max 2 for auth users, 1 for guests)
        max_concurrency = 1 if auth_context.is_guest else 2
        concurrency_acquired = await GenerationConcurrencyManager.acquire(rate_entity_key, max_concurrency)
        if not concurrency_acquired:
            logger.warning(f"generation_failed generation_id={gen_id} reason=concurrency_limit_exceeded")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Maximum concurrent AI generation requests reached. Please wait for active request to finish.",
                headers={
                    "X-Error-Code": "AI_CONCURRENCY_LIMITED",
                    "Retry-After": "2",
                },
            )

        # 8. Quota Check & Atomic Row Reservation (Guest vs User)
        user_msg_reserved = False
        user_msg = Message(
            conversation_id=conv.id,
            generation_id=gen_id,
            sender="user",
            content=user_content_clean,
            idempotency_key=idempotency_key,
            tokens_used=0,
            input_tokens=0,
            output_tokens=0,
            model_used="user-input",
            cost_usd=0.0,
        )

        try:
            if auth_context.is_guest and auth_context.guest_session:
                sess_res = await db.execute(
                    select(GuestSession).where(GuestSession.id == auth_context.guest_session.id).with_for_update()
                )
                guest_sess = sess_res.scalar_one_or_none() or auth_context.guest_session
                guest_limit = config.guest_ai_replies_limit if config else 1
                if guest_sess.ai_replies_used >= guest_limit:
                    logger.warning(f"generation_failed generation_id={gen_id} reason=guest_quota_exceeded")
                    raise HTTPException(
                        status_code=status.HTTP_402_PAYMENT_REQUIRED,
                        detail="Guest trial reply limit reached. Please register or log in to unlock unlimited conversations.",
                        headers={"X-Error-Code": "GUEST_QUOTA_EXCEEDED"},
                    )
                guest_sess.ai_replies_used += 1
                db.add(user_msg)
                await db.commit()
                await db.refresh(user_msg)
                user_msg_reserved = True
            elif not auth_context.is_guest and not auth_context.user.is_superuser:
                await db.execute(
                    select(User).where(User.id == auth_context.user.id).with_for_update()
                )
                await enforce_user_daily_quota(db, auth_context.user, config)
                db.add(user_msg)
                await db.commit()
                await db.refresh(user_msg)
                user_msg_reserved = True
            else:
                db.add(user_msg)
                await db.commit()
                await db.refresh(user_msg)
                user_msg_reserved = True
        except Exception:
            await GenerationConcurrencyManager.release(rate_entity_key)
            raise

        # 9. Model Routing & Token Policy (Dynamic Key & Model Selection)
        is_vip = not auth_context.is_guest and getattr(auth_context.user, "is_premium", False)
        tier_policy = ConversationUsagePolicy.get_tier_policy(is_vip, config)
        max_output_tokens = tier_policy["max_output_tokens"]

        provider, model_name, custom_api_key, custom_in_price, custom_out_price = await _resolve_tier_ai_config(db, is_vip, config)

        # 8. History Retrieval & Periodic Memory Auto-Summarization (Capped at last 50 messages)
        history_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .limit(50)
        )
        past_messages = list(reversed(history_result.scalars().all()))

        if len(past_messages) >= 20 and len(past_messages) % 20 == 0:
            raw_msgs = [{"sender": m.sender, "content": m.content} for m in past_messages[-20:]]
            conv.summary = await summarize_conversation_history(
                character_name=conv.character.name,
                system_prompt=conv.character.system_prompt,
                existing_summary=conv.summary,
                messages_to_summarize=raw_msgs,
                config=config,
            )
            await db.commit()

        recent_messages = past_messages[-RECENT_MESSAGES_LIMIT:]
        message_history = [
            {"sender": m.sender, "content": m.content}
            for m in recent_messages
        ]

        # 9. AI Provider Gateway Call (Guaranteed Concurrency Release in finally block)
        user_display_name = extract_clean_display_name(auth_context, first_name_only=True)
        char_name = conv.character.name if conv.character else "Companion"
        formatted_system_prompt = apply_companion_placeholders(
            conv.character.system_prompt,
            user_name=user_display_name,
            char_name=char_name,
        )
        personalized_system_prompt = (
            f"{formatted_system_prompt}\n\n"
            f"User Context: You are chatting with {user_display_name}. "
            f"Address them by their name ({user_display_name}) naturally when appropriate. Never write their name in all uppercase."
        )

        try:
            try:
                ai_data = await generate_companion_ai_response(
                    provider=provider,
                    model_name=model_name,
                    system_prompt=personalized_system_prompt,
                    character_name=conv.character.name,
                    message_history=message_history,
                    user_message=user_content_clean,
                    memory_summary=conv.summary,
                    config=config,
                    max_output_tokens=max_output_tokens,
                    custom_api_key=custom_api_key,
                    custom_input_price=custom_in_price,
                    custom_output_price=custom_out_price,
                )
            finally:
                await GenerationConcurrencyManager.release(rate_entity_key)
        except Exception as ai_err:
            logger.error(f"generation_failed generation_id={gen_id} error={ai_err}")
            # Revert reserved user message & guest counter on failure
            if user_msg_reserved:
                try:
                    await db.delete(user_msg)
                    if auth_context.is_guest and auth_context.guest_session:
                        auth_context.guest_session.ai_replies_used = max(0, auth_context.guest_session.ai_replies_used - 1)
                    await db.commit()
                except Exception:
                    pass

            await _record_generation_failure_telemetry(
                db=db,
                auth_context=auth_context,
                err=ai_err,
                source=f"REST Chat ({provider}/{model_name})",
            )

            error_code, clean_message = normalize_ai_user_error(ai_err)
            if error_code == "AI_RATE_LIMITED":
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=clean_message,
                    headers={"X-Error-Code": error_code},
                )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=clean_message,
                headers={"X-Error-Code": error_code},
            )

        # 10. Persist Assistant Message + Usage & Cost Accounting Snapshots
        assistant_msg = Message(
            conversation_id=conv.id,
            generation_id=gen_id,
            sender="assistant",
            content=ai_data["content"],
            tokens_used=ai_data["tokens_used"],
            input_tokens=ai_data["input_tokens"],
            output_tokens=ai_data["output_tokens"],
            provider=ai_data.get("provider", provider),
            model_used=ai_data["model_used"],
            usage_source=ai_data.get("usage_source", "provider"),
            generation_status=ai_data.get("status", "success"),
            cost_usd=ai_data["cost_usd"],
            input_price_per_1m=ai_data.get("input_price_per_1m"),
            output_price_per_1m=ai_data.get("output_price_per_1m"),
        )
        db.add(assistant_msg)
        conv.updated_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(assistant_msg)

        logger.info(
            f"generation_completed generation_id={gen_id} conversation_id={conv.id} "
            f"model={assistant_msg.model_used} tokens={assistant_msg.tokens_used} cost={assistant_msg.cost_usd}"
        )

        # 11. Evaluate Ad Eligibility (for registered users)
        show_interstitial = False
        ad_unit = ""
        if not auth_context.is_guest and auth_context.user:
            user_msg_count_res = await db.execute(
                select(func.count(Message.id))
                .join(Conversation, Message.conversation_id == Conversation.id)
                .where(Conversation.user_id == auth_context.user.id, Message.sender == "user")
            )
            user_msg_count = user_msg_count_res.scalar() or 0
            from app.core.ad_policy import AdEligibilityPolicy
            ad_eval = AdEligibilityPolicy.evaluate_interstitial(
                user_message_count=user_msg_count,
                user=auth_context.user,
                config=config,
            )
            show_interstitial = ad_eval["show_ad"]
            ad_unit = ad_eval["ad_unit_id"]

        return GenerationResult(
            assistant_message=assistant_msg,
            show_interstitial_ad=show_interstitial,
            ad_unit_id=ad_unit,
        )

    @staticmethod
    async def generate_response_stream(
        db: AsyncSession,
        auth_context: AuthContext,
        conversation_id: uuid.UUID,
        user_message_text: str,
        idempotency_key: Optional[str] = None,
        config: Optional[AppConfig] = None,
        usage_out: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[str, None]:
        """Execute complete streaming response generation lifecycle (REST SSE & WebSocket)."""
        user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id
        gen_id = uuid.uuid4()
        logger.info(f"generation_started_stream generation_id={gen_id} conversation_id={conversation_id} user_id={user_id_val}")

        # 1. Ownership & Conversation Validation
        result = await db.execute(
            select(Conversation)
            .options(selectinload(Conversation.character))
            .where(Conversation.id == conversation_id, Conversation.user_id == user_id_val)
        )
        conv = result.scalar_one_or_none()
        if not conv:
            logger.warning(f"generation_failed_stream generation_id={gen_id} reason=conversation_not_found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )
        if not conv.character or not conv.character.is_active:
            logger.warning(f"generation_failed_stream generation_id={gen_id} reason=companion_deleted")
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="This companion has been deleted and cannot receive new messages.",
                headers={"X-Error-Code": "COMPANION_DELETED"},
            )

        # 2. Character Access Policy Enforcement
        if auth_context.is_guest:
            if not conv.character.is_featured and conv.character.access_level != "GUEST_ALLOWED":
                logger.warning(f"generation_failed_stream generation_id={gen_id} reason=guest_registration_required")
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Registration required to chat with this character.",
                    headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
                )
        else:
            eval_res = CharacterAccessPolicy.evaluate(conv.character, user=auth_context.user)
            if not eval_res["allowed"]:
                logger.warning(f"generation_failed_stream generation_id={gen_id} reason={eval_res['access_code']}")
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=eval_res["reason"],
                )

        # 3. Input Message Length Protection
        user_content_clean = user_message_text.strip()
        if len(user_content_clean) > MAX_USER_MESSAGE_CHARS:
            logger.warning(f"generation_failed_stream generation_id={gen_id} reason=message_too_long")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Your message is too long ({len(user_content_clean)} characters). Maximum allowed is {MAX_USER_MESSAGE_CHARS} characters.",
                headers={"X-Error-Code": "MESSAGE_TOO_LONG"},
            )

        # 4. Emergency Kill Switch & Platform Capacity Check
        if config and not config.ai_generation_enabled:
            logger.warning(f"generation_failed_stream generation_id={gen_id} reason=ai_generation_disabled")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI generation is temporarily paused by system admin.",
            )
        if config:
            await check_global_ai_capacity(db, config)

        # 5. Idempotency Check (Client Retry Protection)
        if idempotency_key:
            existing_user_msg = (
                await db.execute(
                    select(Message).where(
                        Message.conversation_id == conv.id,
                        Message.idempotency_key == idempotency_key,
                        Message.sender == "user",
                    )
                )
            ).scalar_one_or_none()

            if existing_user_msg:
                existing_assistant_msg = (
                    await db.execute(
                        select(Message)
                        .where(
                            Message.conversation_id == conv.id,
                            Message.created_at >= existing_user_msg.created_at,
                            Message.sender == "assistant",
                        )
                        .order_by(Message.created_at.asc())
                    )
                ).scalars().first()

                if existing_assistant_msg:
                    logger.info(f"generation_idempotent_hit_stream generation_id={gen_id} idempotency_key={idempotency_key}")
                    yield existing_assistant_msg.content
                    if usage_out is not None:
                        usage_out.update({
                            "generation_id": str(existing_assistant_msg.generation_id or gen_id),
                            "message_id": str(existing_assistant_msg.id),
                            "full_content": existing_assistant_msg.content,
                            "tokens_used": existing_assistant_msg.tokens_used,
                            "cost_usd": existing_assistant_msg.cost_usd,
                            "provider": existing_assistant_msg.provider or "cached",
                            "model_used": existing_assistant_msg.model_used or "cached",
                            "status": "success",
                        })
                    return

        # 6. Short-Term Sliding-Window Rate Limit Check (5 attempts / 60s for auth, 3 attempts / 60s for guest)
        rate_entity_key = f"guest:{user_id_val}" if auth_context.is_guest else f"user:{user_id_val}"
        max_rate_attempts = 3 if auth_context.is_guest else 5
        allowed, retry_after = await GenerationRateLimiter.check_and_record(rate_entity_key, max_rate_attempts, 60)
        if not allowed:
            logger.warning(f"generation_failed_stream generation_id={gen_id} reason=rate_limit_exceeded retry_after={retry_after}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Maximum allowed is {max_rate_attempts} requests per 60 seconds.",
                headers={
                    "X-Error-Code": "AI_RATE_LIMITED",
                    "Retry-After": str(retry_after),
                },
            )

        # 7. Active Concurrency Check (Max 2 for auth users, 1 for guests)
        max_concurrency = 1 if auth_context.is_guest else 2
        concurrency_acquired = await GenerationConcurrencyManager.acquire(rate_entity_key, max_concurrency)
        if not concurrency_acquired:
            logger.warning(f"generation_failed_stream generation_id={gen_id} reason=concurrency_limit_exceeded")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Maximum concurrent AI generation requests reached. Please wait for active request to finish.",
                headers={
                    "X-Error-Code": "AI_CONCURRENCY_LIMITED",
                    "Retry-After": "2",
                },
            )

        # 8. Quota Check & Atomic Row Reservation (Guest vs User)
        user_msg_reserved = False
        user_msg = Message(
            conversation_id=conv.id,
            generation_id=gen_id,
            sender="user",
            content=user_content_clean,
            idempotency_key=idempotency_key,
            tokens_used=0,
            input_tokens=0,
            output_tokens=0,
            model_used="user-input",
            cost_usd=0.0,
        )

        try:
            if auth_context.is_guest and auth_context.guest_session:
                sess_res = await db.execute(
                    select(GuestSession).where(GuestSession.id == auth_context.guest_session.id).with_for_update()
                )
                guest_sess = sess_res.scalar_one_or_none() or auth_context.guest_session
                guest_limit = config.guest_ai_replies_limit if config else 1
                if guest_sess.ai_replies_used >= guest_limit:
                    logger.warning(f"generation_failed_stream generation_id={gen_id} reason=guest_quota_exceeded")
                    raise HTTPException(
                        status_code=status.HTTP_402_PAYMENT_REQUIRED,
                        detail="Guest trial reply limit reached. Please register or log in to unlock unlimited conversations.",
                        headers={"X-Error-Code": "GUEST_QUOTA_EXCEEDED"},
                    )
                guest_sess.ai_replies_used += 1
                db.add(user_msg)
                await db.commit()
                await db.refresh(user_msg)
                user_msg_reserved = True
            elif not auth_context.is_guest and not auth_context.user.is_superuser:
                await db.execute(
                    select(User).where(User.id == auth_context.user.id).with_for_update()
                )
                await enforce_user_daily_quota(db, auth_context.user, config)
                db.add(user_msg)
                await db.commit()
                await db.refresh(user_msg)
                user_msg_reserved = True
            else:
                db.add(user_msg)
                await db.commit()
                await db.refresh(user_msg)
                user_msg_reserved = True
        except Exception:
            await GenerationConcurrencyManager.release(rate_entity_key)
            raise

        # 8. Model Routing & Token Policy (Dynamic Key & Model Selection)
        is_vip = not auth_context.is_guest and getattr(auth_context.user, "is_premium", False)
        tier_policy = ConversationUsagePolicy.get_tier_policy(is_vip, config)
        max_output_tokens = tier_policy["max_output_tokens"]

        provider, model_name, custom_api_key, custom_in_price, custom_out_price = await _resolve_tier_ai_config(db, is_vip, config)

        # 7. Message History Retrieval (Capped at last 50 messages for scalability)
        history_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .limit(50)
        )
        past_messages = list(reversed(history_result.scalars().all()))

        if len(past_messages) >= 20 and len(past_messages) % 20 == 0:
            raw_msgs = [{"sender": m.sender, "content": m.content} for m in past_messages[-20:]]
            conv.summary = await summarize_conversation_history(
                character_name=conv.character.name,
                system_prompt=conv.character.system_prompt,
                existing_summary=conv.summary,
                messages_to_summarize=raw_msgs,
                config=config,
            )
            await db.commit()

        recent_messages = past_messages[-RECENT_MESSAGES_LIMIT:]
        message_history = [
            {"sender": m.sender, "content": m.content}
            for m in recent_messages[:-1]
        ]

        user_display_name = extract_clean_display_name(auth_context, first_name_only=True)
        char_name = conv.character.name if conv.character else "Companion"
        formatted_system_prompt = apply_companion_placeholders(
            conv.character.system_prompt,
            user_name=user_display_name,
            char_name=char_name,
        )
        personalized_system_prompt = (
            f"{formatted_system_prompt}\n\n"
            f"User Context: You are chatting with {user_display_name}. "
            f"Address them by their name ({user_display_name}) naturally when appropriate. Never write their name in all uppercase."
        )

        # 8. Yield Stream Chunks token-by-token (Guaranteed Concurrency Release in finally block)
        full_chunks = []
        gateway_usage: Dict[str, Any] = {}
        try:
            try:
                async for chunk in generate_companion_ai_response_stream(
                    provider=provider,
                    model_name=model_name,
                    system_prompt=personalized_system_prompt,
                    character_name=conv.character.name,
                    message_history=message_history,
                    user_message=user_content_clean,
                    memory_summary=conv.summary,
                    config=config,
                    max_output_tokens=max_output_tokens,
                    usage_out=gateway_usage,
                    custom_api_key=custom_api_key,
                    custom_input_price=custom_in_price,
                    custom_output_price=custom_out_price,
                ):
                    full_chunks.append(chunk)
                    yield chunk
            finally:
                await GenerationConcurrencyManager.release(rate_entity_key)
        except Exception as stream_err:
            logger.error(f"generation_failed_stream generation_id={gen_id} chunks_emitted={len(full_chunks)} error={stream_err}")
            # Revert reserved user message & guest quota on provider failure
            if user_msg_reserved:
                try:
                    await db.delete(user_msg)
                    if auth_context.is_guest and auth_context.guest_session:
                        auth_context.guest_session.ai_replies_used = max(0, auth_context.guest_session.ai_replies_used - 1)
                    await db.commit()
                except Exception:
                    pass

            await _record_generation_failure_telemetry(
                db=db,
                auth_context=auth_context,
                err=stream_err,
                source=f"Stream Chat ({provider}/{model_name})",
            )
            raise stream_err

        full_response = "".join(full_chunks)
        if not full_response or gateway_usage.get("status") != "success":
            logger.warning(f"generation_partial_stream generation_id={gen_id} chunks_emitted={len(full_chunks)}")
            if user_msg_reserved:
                try:
                    await db.delete(user_msg)
                    if auth_context.is_guest and auth_context.guest_session:
                        auth_context.guest_session.ai_replies_used = max(0, auth_context.guest_session.ai_replies_used - 1)
                    await db.commit()
                except Exception:
                    pass
            empty_err = RuntimeError("Received empty or failed streaming response from AI service.")
            await _record_generation_failure_telemetry(
                db=db,
                auth_context=auth_context,
                err=empty_err,
                source=f"Stream Chat ({provider}/{model_name})",
            )
            raise empty_err

        in_tokens = gateway_usage.get("input_tokens", 0)
        out_tokens = gateway_usage.get("output_tokens", 0)
        tot_tokens = gateway_usage.get("total_tokens", in_tokens + out_tokens)
        used_model_name = gateway_usage.get("model", model_name)
        cost = gateway_usage.get("cost_usd", 0.0)
        usage_src = gateway_usage.get("usage_source", "provider")
        in_price_1m = gateway_usage.get("input_price_per_1m")
        out_price_1m = gateway_usage.get("output_price_per_1m")

        assistant_msg = Message(
            conversation_id=conv.id,
            generation_id=gen_id,
            sender="assistant",
            content=full_response,
            tokens_used=tot_tokens,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            provider=gateway_usage.get("provider", provider),
            model_used=used_model_name,
            usage_source=usage_src,
            generation_status="success",
            cost_usd=cost,
            input_price_per_1m=in_price_1m,
            output_price_per_1m=out_price_1m,
        )
        db.add(assistant_msg)
        conv.updated_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(assistant_msg)

        logger.info(
            f"generation_completed_stream generation_id={gen_id} conversation_id={conv.id} "
            f"model={assistant_msg.model_used} tokens={tot_tokens} cost={cost}"
        )

        # 11. Evaluate Ad Eligibility (for registered users)
        show_interstitial = False
        ad_unit = ""
        if not auth_context.is_guest and auth_context.user:
            user_msg_count_res = await db.execute(
                select(func.count(Message.id))
                .join(Conversation, Message.conversation_id == Conversation.id)
                .where(Conversation.user_id == auth_context.user.id, Message.sender == "user")
            )
            user_msg_count = user_msg_count_res.scalar() or 0
            from app.core.ad_policy import AdEligibilityPolicy
            ad_eval = AdEligibilityPolicy.evaluate_interstitial(
                user_message_count=user_msg_count,
                user=auth_context.user,
                config=config,
            )
            show_interstitial = ad_eval["show_ad"]
            ad_unit = ad_eval["ad_unit_id"]

        if usage_out is not None:
            usage_out.update({
                "generation_id": str(gen_id),
                "message_id": str(assistant_msg.id),
                "full_content": full_response,
                "input_tokens": in_tokens,
                "output_tokens": out_tokens,
                "tokens_used": tot_tokens,
                "model_used": used_model_name,
                "usage_source": usage_src,
                "cost_usd": cost,
                "input_price_per_1m": in_price_1m,
                "output_price_per_1m": out_price_1m,
                "show_interstitial_ad": show_interstitial,
                "ad_unit_id": ad_unit,
                "status": "success",
            })
