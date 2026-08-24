import json
import random
import uuid
from datetime import datetime, timezone
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AuthContext, get_current_active_user, get_current_auth_context, get_db, get_system_config
from app.core.character_access import CharacterAccessPolicy
from app.core.quota import check_global_ai_capacity, enforce_user_daily_quota
from app.models.character import Character
from app.models.config import AppConfig
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.message import Message
from app.models.user import User
from app.schemas.chat import (
    ConversationCreate,
    ConversationResponse,
    MessageCreate,
    MessageResponse,
)
from app.services.ai_gateway import (
    calculate_ai_cost,
    generate_companion_ai_response,
    generate_companion_ai_response_stream,
)
from app.services.gemini import summarize_conversation_history

router = APIRouter()


def resolve_formatted_greeting(character: Character, auth_context: AuthContext) -> str:
    """Extract display name, pick a candidate greeting from multiline/JSON array, and substitute {user_name}."""
    if not character or not character.greeting:
        return f"Hello! I'm {character.name if character else 'your companion'}. Happy to talk with you! 💕"

    # Resolve display name
    if auth_context.is_guest:
        user_name = auth_context.guest_session.full_name if hasattr(auth_context.guest_session, "full_name") and auth_context.guest_session.full_name else "friend"
    else:
        user = auth_context.user
        user_name = user.full_name or getattr(user, "username", None) or "friend"

    raw_greeting = character.greeting.strip()
    candidate_greetings = []

    # Check if greeting uses explicit delimiter |||
    if "|||" in raw_greeting:
        candidate_greetings = [g.strip() for g in raw_greeting.split("|||") if g.strip()]
    # Check if greeting is JSON array
    elif raw_greeting.startswith("[") and raw_greeting.endswith("]"):
        try:
            parsed = json.loads(raw_greeting)
            if isinstance(parsed, list):
                candidate_greetings = [str(g).strip() for g in parsed if str(g).strip()]
        except Exception:
            pass

    # Fallback to multiline splitting by \n if not ||| or JSON array
    if not candidate_greetings:
        candidate_greetings = [g.strip() for g in raw_greeting.split("\n") if g.strip()]

    selected = random.choice(candidate_greetings) if candidate_greetings else raw_greeting

    # Template replacement
    return selected.replace("{user_name}", user_name)




@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    body: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Get or create the single persistent chat room for the authenticated user/guest and character."""
    result = await db.execute(select(Character).where(Character.id == body.character_id))
    character = result.scalar_one_or_none()

    if not character or not character.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Character not found or inactive"
        )

    # Guest tier character permission check
    if auth_context.is_guest:
        if not character.is_featured and character.access_level != "GUEST_ALLOWED":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Registration required to chat with this character. Please register or log in.",
                headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
            )
        user_id_val = auth_context.guest_session.id
        
        # Foreign key safety check for guest user record in users table
        guest_user = await db.scalar(select(User).where(User.id == user_id_val))
        if not guest_user:
            now_utc = datetime.now(timezone.utc)
            guest_user = User(
                id=user_id_val,
                email=f"guest_{user_id_val.hex[:12]}@lashara.guest",
                hashed_password=f"guest_hash_{user_id_val.hex[:16]}",
                full_name="Stranger!",
                is_active=True,
                is_verified=False,
                is_premium=False,
                created_at=now_utc,
            )
            db.add(guest_user)
            await db.commit()
    else:
        current_user = auth_context.user
        if not character.is_public and character.creator_id != current_user.id and not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Character not found"
            )

        eval_res = CharacterAccessPolicy.evaluate(character, user=current_user)
        if not eval_res["allowed"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=eval_res["reason"],
            )
        user_id_val = current_user.id

    existing_result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.user_id == user_id_val, Conversation.character_id == character.id)
        .order_by(Conversation.updated_at.desc())
    )
    existing_conv = existing_result.scalars().first()

    if existing_conv:
        return existing_conv

    conv = Conversation(
        user_id=user_id_val,
        character_id=character.id,
        title=f"Chat with {character.name}",
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)

    if character.greeting:
        formatted_content = resolve_formatted_greeting(character, auth_context)
        greeting_msg = Message(
            conversation_id=conv.id,
            sender="assistant",
            content=formatted_content,
            tokens_used=0,
            input_tokens=0,
            output_tokens=0,
            model_used="system-greeting",
            cost_usd=0.0,
        )
        db.add(greeting_msg)
        await db.commit()

    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.id == conv.id)
    )
    return result.scalar_one()


@router.get("", response_model=List[ConversationResponse])
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """List all active conversations for the authenticated user or guest."""
    user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id

    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.user_id == user_id_val)
        .order_by(Conversation.updated_at.desc())
    )
    return result.scalars().all()


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Get conversation details by ID."""
    user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id

    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.id == conversation_id, Conversation.user_id == user_id_val)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )
    return conv


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
async def list_messages(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Fetch message history for a conversation."""
    user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id

    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id_val)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )

    msg_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    return msg_result.scalars().all()


@router.post("/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    conversation_id: uuid.UUID,
    body: MessageCreate,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Send user message routed to Free or VIP AI Model based on user/guest tier with cost tracking."""
    user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id

    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.id == conversation_id, Conversation.user_id == user_id_val)
    )
    conv = result.scalar_one_or_none()
    if not conv or not conv.character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )

    if auth_context.is_guest:
        if not conv.character.is_featured and conv.character.access_level != "GUEST_ALLOWED":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Registration required to chat with this character.",
                headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
            )
    else:
        current_user = auth_context.user
        eval_res = CharacterAccessPolicy.evaluate(conv.character, user=current_user)
        if not eval_res["allowed"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=eval_res["reason"],
            )

    # 0. User Input Length Protection (Max 10,000 characters)
    from app.core.conversation_policy import (
        ConversationUsagePolicy,
        MAX_USER_MESSAGE_CHARS,
        RECENT_MESSAGES_LIMIT,
    )
    user_content_clean = body.content.strip()
    if len(user_content_clean) > MAX_USER_MESSAGE_CHARS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Your message is too long ({len(user_content_clean)} characters). Maximum allowed is {MAX_USER_MESSAGE_CHARS} characters. Please shorten it and try again.",
            headers={"X-Error-Code": "MESSAGE_TOO_LONG"},
        )

    config = await get_system_config(db)

    # 1. AI Emergency Kill Switch Check
    if not config.ai_generation_enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI generation is temporarily paused by system admin.",
        )

    # 1b. Global Platform Daily AI Capacity Limit Check
    if await check_global_ai_capacity(db, config):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Global daily AI capacity limit reached. Please try again tomorrow.",
        )

    # 2. Idempotency Check (Mobile Retry Guard)
    if body.idempotency_key:
        existing_user_msg = (
            await db.execute(
                select(Message)
                .where(
                    Message.conversation_id == conv.id,
                    Message.idempotency_key == body.idempotency_key,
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
                return existing_assistant_msg

    # 3. Quota Check & Atomic Reservation (Guest vs Free User vs VIP User)
    user_msg_reserved = False
    user_msg = Message(
        conversation_id=conv.id,
        sender="user",
        content=user_content_clean,
        idempotency_key=body.idempotency_key,
        tokens_used=0,
        input_tokens=0,
        output_tokens=0,
        model_used="user-input",
        cost_usd=0.0,
    )

    if auth_context.is_guest:
        # Atomic lock on GuestSession row to prevent concurrent request quota bypass
        sess_res = await db.execute(
            select(GuestSession).where(GuestSession.id == auth_context.guest_session.id).with_for_update()
        )
        guest_sess = sess_res.scalar_one_or_none() or auth_context.guest_session
        guest_limit = config.guest_ai_replies_limit if config else 1
        if guest_sess.ai_replies_used >= guest_limit:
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
    elif not auth_context.user.is_superuser:
        current_user = auth_context.user
        await db.execute(
            select(User).where(User.id == current_user.id).with_for_update()
        )
        await enforce_user_daily_quota(db, current_user, config)
        db.add(user_msg)
        await db.commit()
        await db.refresh(user_msg)
        user_msg_reserved = True
    else:
        db.add(user_msg)
        await db.commit()
        await db.refresh(user_msg)
        user_msg_reserved = True

    # Route AI Provider, Model, and Output Token Limits based on user tier (VIP vs Free / Guest)
    is_vip = not auth_context.is_guest and getattr(auth_context.user, "is_premium", False)
    tier_policy = ConversationUsagePolicy.get_tier_policy(is_vip, config)
    max_output_tokens = tier_policy["max_output_tokens"]

    if is_vip:
        provider = config.vip_user_provider or "gemini"
        model_name = config.vip_user_model or "gemini-3.6-flash"
    else:
        provider = config.free_user_provider or "gemini"
        model_name = config.free_user_model or "gemini-3.6-flash"

    history_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conv.id)
        .order_by(Message.created_at.asc())
    )
    past_messages = history_result.scalars().all()

    # Periodic Auto-Summarization: Summarize every 20 messages into conv.summary
    if len(past_messages) >= 20 and len(past_messages) % 20 == 0:
        raw_msgs = [{"sender": m.sender, "content": m.content} for m in past_messages[-20:]]
        conv.summary = summarize_conversation_history(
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

    try:
        ai_data = await generate_companion_ai_response(
            provider=provider,
            model_name=model_name,
            system_prompt=conv.character.system_prompt,
            character_name=conv.character.name,
            message_history=message_history,
            user_message=user_content_clean,
            memory_summary=conv.summary,
            config=config,
            max_output_tokens=max_output_tokens,
        )
    except Exception as ai_err:
        # Revert reserved message & guest quota on provider failure
        if user_msg_reserved:
            try:
                await db.delete(user_msg)
                if auth_context.is_guest and auth_context.guest_session:
                    auth_context.guest_session.ai_replies_used = max(0, auth_context.guest_session.ai_replies_used - 1)
                await db.commit()
            except Exception:
                pass

        err_str = str(ai_err)
        if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="AI service rate limit reached. Please wait a few seconds and try again.",
            )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {err_str}",
        )

    assistant_msg = Message(
        conversation_id=conv.id,
        sender="assistant",
        content=ai_data["content"],
        tokens_used=ai_data["tokens_used"],
        input_tokens=ai_data["input_tokens"],
        output_tokens=ai_data["output_tokens"],
        model_used=ai_data["model_used"],
        cost_usd=ai_data["cost_usd"],
    )
    db.add(assistant_msg)
    conv.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(assistant_msg)

    msg_resp = MessageResponse.model_validate(assistant_msg)

    # Evaluate Ad Eligibility for registered users
    if not auth_context.is_guest and auth_context.user:
        current_user = auth_context.user
        user_msg_count_res = await db.execute(
            select(func.count(Message.id))
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(Conversation.user_id == current_user.id, Message.sender == "user")
        )
        user_msg_count = user_msg_count_res.scalar() or 0

        from app.core.ad_policy import AdEligibilityPolicy
        ad_eval = AdEligibilityPolicy.evaluate_interstitial(
            user_message_count=user_msg_count,
            user=current_user,
            config=config,
        )

        msg_resp.show_interstitial_ad = ad_eval["show_ad"]
        msg_resp.ad_unit_id = ad_eval["ad_unit_id"]

    return msg_resp


@router.post("/{conversation_id}/messages/stream")
async def send_message_stream(
    conversation_id: uuid.UUID,
    body: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Stream AI companion response routed to Free or VIP AI Model based on user subscription tier."""
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    )
    conv = result.scalar_one_or_none()
    if not conv or not conv.character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )

    eval_res = CharacterAccessPolicy.evaluate(conv.character, user=current_user)
    if not eval_res["allowed"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=eval_res["reason"],
        )

    config = await get_system_config(db)

    # 1. AI Emergency Kill Switch Check
    if not config.ai_generation_enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI generation is temporarily paused by system admin.",
        )

    # 1b. Global Platform Daily AI Capacity Limit Check
    if await check_global_ai_capacity(db, config):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Global daily AI capacity limit reached. Please try again tomorrow.",
        )

    # 2. Idempotency Check (Mobile Retry Guard)
    if body.idempotency_key:
        existing_user_msg = (
            await db.execute(
                select(Message)
                .where(
                    Message.conversation_id == conv.id,
                    Message.idempotency_key == body.idempotency_key,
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
                async def sse_idempotent_generator():
                    payload = json.dumps({"chunk": existing_assistant_msg.content})
                    yield f"data: {payload}\n\n"
                    done_payload = json.dumps({"event": "done", "message_id": str(existing_assistant_msg.id)})
                    yield f"data: {done_payload}\n\n"

                return StreamingResponse(sse_idempotent_generator(), media_type="text/event-stream")

    # 3. User Daily Quota Check (Free & VIP)
    if not current_user.is_superuser:
        # Atomic lock on User row to prevent concurrent request quota bypass
        await db.execute(
            select(User).where(User.id == current_user.id).with_for_update()
        )
        await enforce_user_daily_quota(db, current_user, config)

    user_msg = Message(
        conversation_id=conv.id,
        sender="user",
        content=body.content.strip(),
        idempotency_key=body.idempotency_key,
        tokens_used=0,
        input_tokens=0,
        output_tokens=0,
        model_used="user-input",
        cost_usd=0.0,
    )
    db.add(user_msg)
    await db.commit()

    # Route AI Provider and Model based on user tier (VIP Premium vs Free)
    if current_user.is_premium:
        provider = config.vip_user_provider or "gemini"
        model_name = config.vip_user_model or "gemini-2.5-flash"
    else:
        provider = config.free_user_provider or "gemini"
        model_name = config.free_user_model or "gemini-2.5-flash"

    history_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conv.id)
        .order_by(Message.created_at.asc())
    )
    past_messages = history_result.scalars().all()

    if len(past_messages) >= 20 and len(past_messages) % 20 == 0:
        raw_msgs = [{"sender": m.sender, "content": m.content} for m in past_messages[-20:]]
        conv.summary = summarize_conversation_history(
            character_name=conv.character.name,
            system_prompt=conv.character.system_prompt,
            existing_summary=conv.summary,
            messages_to_summarize=raw_msgs,
            config=config,
        )
        await db.commit()

    recent_messages = past_messages[-10:]
    message_history = [
        {"sender": m.sender, "content": m.content}
        for m in recent_messages[:-1]
    ]

    async def sse_event_generator():
        full_content_chunks = []
        async for chunk in generate_companion_ai_response_stream(
            provider=provider,
            model_name=model_name,
            system_prompt=conv.character.system_prompt,
            character_name=conv.character.name,
            message_history=message_history,
            user_message=body.content.strip(),
            memory_summary=conv.summary,
            config=config,
        ):
            full_content_chunks.append(chunk)
            payload = json.dumps({"chunk": chunk})
            yield f"data: {payload}\n\n"

        full_content = "".join(full_content_chunks)
        in_tokens = (len(body.content) + len(conv.character.system_prompt)) // 4
        out_tokens = len(full_content) // 4
        tot_tokens = in_tokens + out_tokens
        cost = calculate_ai_cost(model_name, in_tokens, out_tokens)

        assistant_msg = Message(
            conversation_id=conv.id,
            sender="assistant",
            content=full_content,
            tokens_used=tot_tokens,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            model_used=model_name,
            cost_usd=cost,
        )
        db.add(assistant_msg)
        conv.updated_at = datetime.now(timezone.utc)
        await db.commit()

        done_payload = json.dumps({"event": "done", "message_id": str(assistant_msg.id)})
        yield f"data: {done_payload}\n\n"

    return StreamingResponse(sse_event_generator(), media_type="text/event-stream")


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Reset a conversation: clear message history, memory summary, and restore initial character greeting."""
    user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id

    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.id == conversation_id, Conversation.user_id == user_id_val)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )

    # 1. Delete all existing messages in this conversation
    messages_res = await db.execute(
        select(Message).where(Message.conversation_id == conv.id)
    )
    messages = messages_res.scalars().all()
    for msg in messages:
        await db.delete(msg)

    # 2. Reset conversation summary memory
    conv.summary = None
    conv.updated_at = datetime.now(timezone.utc)

    # 3. Re-insert initial character greeting message if defined
    if conv.character and conv.character.greeting:
        formatted_content = resolve_formatted_greeting(conv.character, auth_context)
        greeting_msg = Message(
            conversation_id=conv.id,
            sender="assistant",
            content=formatted_content,
            tokens_used=0,
            input_tokens=0,
            output_tokens=0,
            model_used="system-greeting",
            cost_usd=0.0,
        )
        db.add(greeting_msg)

    await db.commit()
    return {"message": "Conversation reset successfully.", "conversation_id": str(conv.id)}
