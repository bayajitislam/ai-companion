import json
import random
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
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
from app.core.conversation_policy import (
    apply_companion_placeholders,
    extract_clean_display_name,
    format_clean_user_display_name,
)
from app.services.gemini import summarize_conversation_history

router = APIRouter()


def resolve_formatted_greeting(character: Character, auth_context: AuthContext) -> str:
    """Extract display name, pick a candidate greeting, and substitute all user/character placeholders."""
    if not character or not character.greeting:
        return f"Hello! I'm {character.name if character else 'your companion'}. Happy to talk with you! 💕"

    user_name = extract_clean_display_name(auth_context, first_name_only=True)
    char_name = character.name if character else "Companion"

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

    # Comprehensive template replacement (supports {{user.name}}, {user.name}, {user}, {{char.name}}, etc.)
    return apply_companion_placeholders(selected, user_name=user_name, char_name=char_name)





def to_conversation_response(conv: Conversation, last_message: Optional[str] = None) -> ConversationResponse:
    """Format conversation response with accurate is_archived status based on companion lifecycle."""
    is_archived = conv.character is None or not conv.character.is_active
    msg = last_message
    if msg is None and "messages" in conv.__dict__ and conv.messages:
        msg = conv.messages[-1].content
    return ConversationResponse(
        id=conv.id,
        user_id=conv.user_id,
        character_id=conv.character_id,
        title=conv.title,
        character=conv.character,
        is_archived=is_archived,
        last_message=msg,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
    )


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    body: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Get or create the single persistent chat room for the authenticated user/guest and character."""
    user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id

    result = await db.execute(select(Character).where(Character.id == body.character_id))
    character = result.scalar_one_or_none()

    if not character or not character.is_active:
        # Graceful Archive Fallback: If companion was deleted, check if user already has an existing conversation
        existing_result = await db.execute(
            select(Conversation)
            .options(selectinload(Conversation.character))
            .where(Conversation.user_id == user_id_val, Conversation.character_id == body.character_id)
            .order_by(Conversation.updated_at.desc())
        )
        existing_conv = existing_result.scalars().first()
        if existing_conv:
            return to_conversation_response(existing_conv)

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

    existing_result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.user_id == user_id_val, Conversation.character_id == character.id)
        .order_by(Conversation.updated_at.desc())
    )
    existing_conv = existing_result.scalars().first()

    if existing_conv:
        return to_conversation_response(existing_conv)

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
        .options(
            selectinload(Conversation.character),
            selectinload(Conversation.messages),
        )
        .where(Conversation.id == conv.id)
    )
    return to_conversation_response(result.scalar_one())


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
    conversations = result.scalars().all()
    if not conversations:
        return []

    conv_ids = [c.id for c in conversations]
    latest_msg_map: dict = {}

    if conv_ids:
        latest_created_sub = (
            select(
                Message.conversation_id,
                func.max(Message.created_at).label("max_created_at"),
            )
            .where(Message.conversation_id.in_(conv_ids))
            .group_by(Message.conversation_id)
            .subquery()
        )
        latest_msgs_res = await db.execute(
            select(Message.conversation_id, Message.content)
            .join(
                latest_created_sub,
                (Message.conversation_id == latest_created_sub.c.conversation_id)
                & (Message.created_at == latest_created_sub.c.max_created_at),
            )
        )
        for row in latest_msgs_res.all():
            latest_msg_map[row[0]] = row[1]

    return [
        to_conversation_response(c, last_message=latest_msg_map.get(c.id))
        for c in conversations
    ]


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

    last_msg_res = await db.execute(
        select(Message.content)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(1)
    )
    last_msg = last_msg_res.scalar_one_or_none()

    return to_conversation_response(conv, last_message=last_msg)


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
async def list_messages(
    conversation_id: uuid.UUID,
    limit: Optional[int] = Query(None, ge=1, le=100, description="Max messages to return"),
    before_created_at: Optional[datetime] = Query(None, description="Cursor timestamp for fetching older messages"),
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Fetch message history for a conversation with optional cursor pagination."""
    user_id_val = auth_context.guest_session.id if auth_context.is_guest else auth_context.user.id

    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id_val)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )

    stmt = select(Message).where(Message.conversation_id == conversation_id)
    if before_created_at:
        stmt = stmt.where(Message.created_at < before_created_at)

    if limit:
        stmt = stmt.order_by(Message.created_at.desc()).limit(limit)
        msg_result = await db.execute(stmt)
        return list(reversed(msg_result.scalars().all()))

    stmt = stmt.order_by(Message.created_at.asc())
    msg_result = await db.execute(stmt)
    return msg_result.scalars().all()


@router.post("/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    conversation_id: uuid.UUID,
    body: MessageCreate,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Send user message routed to Free or VIP AI Model based on user/guest tier with cost tracking."""
    from app.services.conversation_generation_service import ConversationGenerationService
    config = await get_system_config(db)
    res = await ConversationGenerationService.generate_response(
        db=db,
        auth_context=auth_context,
        conversation_id=conversation_id,
        user_message_text=body.content,
        idempotency_key=body.idempotency_key,
        config=config,
    )
    msg_resp = MessageResponse.model_validate(res.assistant_message)
    msg_resp.show_interstitial_ad = res.show_interstitial_ad
    msg_resp.ad_unit_id = res.ad_unit_id
    return msg_resp


@router.post("/{conversation_id}/messages/stream")
async def send_message_stream(
    conversation_id: uuid.UUID,
    body: MessageCreate,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Stream AI companion response routed to Free or VIP AI Model based on user subscription tier."""
    from app.services.conversation_generation_service import ConversationGenerationService
    from app.services.telemetry import normalize_ai_user_error

    config = await get_system_config(db)

    usage_out: Dict[str, Any] = {}
    stream_gen = ConversationGenerationService.generate_response_stream(
        db=db,
        auth_context=auth_context,
        conversation_id=conversation_id,
        user_message_text=body.content,
        idempotency_key=body.idempotency_key,
        config=config,
        usage_out=usage_out,
    )

    # Prime generator to evaluate pre-flight checks (quota, kill switch, character access) before committing HTTP 200 response headers
    first_chunk = None
    try:
        first_chunk = await stream_gen.__anext__()
    except StopAsyncIteration:
        pass
    except HTTPException:
        raise
    except Exception as stream_err:
        err_code, clean_msg = normalize_ai_user_error(stream_err)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS if err_code == "AI_RATE_LIMITED" else status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=clean_msg,
            headers={"X-Error-Code": err_code},
        )

    async def sse_event_generator():
        try:
            if first_chunk is not None:
                payload = json.dumps({"chunk": first_chunk})
                yield f"data: {payload}\n\n"

            async for chunk in stream_gen:
                payload = json.dumps({"chunk": chunk})
                yield f"data: {payload}\n\n"

            if usage_out.get("status") == "success":
                done_payload = json.dumps({"event": "done", "message_id": usage_out.get("message_id", "")})
                yield f"data: {done_payload}\n\n"
            else:
                error_payload = json.dumps({
                    "event": "error",
                    "error_code": "AI_GENERATION_FAILED",
                    "detail": "Something went wrong while generating a reply. Please try again in a moment.",
                })
                yield f"data: {error_payload}\n\n"
        except Exception as stream_err:
            err_code, clean_msg = normalize_ai_user_error(stream_err)
            error_payload = json.dumps({"event": "error", "error_code": err_code, "detail": clean_msg})
            yield f"data: {error_payload}\n\n"

    return StreamingResponse(sse_event_generator(), media_type="text/event-stream")


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Delete or reset a conversation:
    - If companion is deleted or inactive (Archived) -> permanently deletes the conversation row and messages.
    - If companion is active -> clears messages, resets summary, and restores initial character greeting.
    """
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

    # 2. Check if companion is archived (deleted or inactive)
    is_archived = conv.character is None or not conv.character.is_active or getattr(conv.character, "is_deleted", False)

    if is_archived:
        # Permanently delete the archived conversation record
        await db.delete(conv)
        await db.commit()
        return {"message": "Archived conversation permanently deleted.", "conversation_id": str(conv.id)}

    # 3. For active characters: Reset conversation summary memory & re-insert initial greeting
    conv.summary = None
    conv.updated_at = datetime.now(timezone.utc)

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
