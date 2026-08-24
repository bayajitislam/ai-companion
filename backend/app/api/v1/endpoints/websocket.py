import json
import uuid
from datetime import datetime, timezone
from typing import Optional
import jwt
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AuthContext, get_db, get_system_config
from app.core.character_access import CharacterAccessPolicy
from app.core.config import settings
from app.core.quota import check_global_ai_capacity, get_user_daily_quota_status
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.guest import GuestSession
from app.models.message import Message
from app.models.user import User
from app.schemas.token import TokenPayload
from app.services.ai_gateway import (
    calculate_ai_cost,
    generate_companion_ai_response_stream,
)

router = APIRouter()


async def get_ws_auth_context(token: Optional[str], db: AsyncSession) -> Optional[AuthContext]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        if payload.get("type") != "access":
            return None
        token_data = TokenPayload(**payload)
        if token_data.sub is None:
            return None

        # 1. Guest Session Token
        if token_data.is_guest or payload.get("is_guest") is True:
            guest_id = uuid.UUID(token_data.sub)
            result = await db.execute(select(GuestSession).where(GuestSession.id == guest_id))
            guest_session = result.scalar_one_or_none()
            if not guest_session:
                return None
            return AuthContext(is_guest=True, guest_session=guest_session, role_tier="guest")

        # 2. Registered User Token
        user_id = uuid.UUID(token_data.sub)
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            return None
        return AuthContext(is_guest=False, user=user, role_tier="premium" if user.is_premium else "regular")
    except Exception:
        return None


@router.websocket("/conversations/{conversation_id}")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    conversation_id: uuid.UUID,
    token: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Bidirectional WebSocket route for real-time companion chat & streaming AI responses."""
    await websocket.accept()

    auth_context = await get_ws_auth_context(token, db)
    if not auth_context:
        await websocket.send_json({"type": "error", "message": "Authentication failed"})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user_val = auth_context.guest_session if auth_context.is_guest else auth_context.user
    user_id_val = user_val.id

    config = await get_system_config(db)
    if not config.ai_generation_enabled:
        await websocket.send_json({"type": "error", "message": "AI generation is temporarily paused by system admin."})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Fetch conversation & character
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.id == conversation_id, Conversation.user_id == user_id_val)
    )
    conv = result.scalar_one_or_none()
    if not conv or not conv.character:
        await websocket.send_json({"type": "error", "message": "Conversation not found"})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Enforce Server-Side Character Access Policy on WebSocket connection
    if not auth_context.is_guest:
        eval_res = CharacterAccessPolicy.evaluate(conv.character, user=auth_context.user)
        if not eval_res["allowed"]:
            await websocket.send_json({"type": "error", "message": eval_res["reason"]})
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

    try:
        while True:
            raw_data = await websocket.receive_text()
            try:
                payload = json.loads(raw_data)
            except Exception:
                await websocket.send_json({"type": "error", "message": "Invalid JSON frame"})
                continue

            user_text = payload.get("content", "").strip()
            if not user_text:
                continue

            from app.core.conversation_policy import (
                ConversationUsagePolicy,
                MAX_USER_MESSAGE_CHARS,
                RECENT_MESSAGES_LIMIT,
            )

            if len(user_text) > MAX_USER_MESSAGE_CHARS:
                await websocket.send_json(
                    {
                        "type": "error",
                        "message": f"Message content exceeds maximum length of {MAX_USER_MESSAGE_CHARS} characters.",
                    }
                )
                continue

            try:
                await check_global_ai_capacity(db, config)
            except HTTPException as cap_err:
                await websocket.send_json({"type": "error", "message": cap_err.detail})
                continue

            # Check User / Guest Daily Quota & Atomic Reservation
            user_msg_reserved = False
            user_msg = Message(
                conversation_id=conv.id,
                sender="user",
                content=user_text,
                tokens_used=0,
            )

            if auth_context.is_guest and auth_context.guest_session:
                sess_res = await db.execute(
                    select(GuestSession).where(GuestSession.id == auth_context.guest_session.id).with_for_update()
                )
                guest_sess = sess_res.scalar_one_or_none() or auth_context.guest_session
                guest_limit = config.guest_ai_replies_limit if config else 1
                if guest_sess.ai_replies_used >= guest_limit:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "message": "Guest trial limit reached. Please register or log in to continue chatting!",
                        }
                    )
                    continue
                guest_sess.ai_replies_used += 1
                db.add(user_msg)
                await db.commit()
                await db.refresh(user_msg)
                user_msg_reserved = True
            elif not auth_context.is_guest and not auth_context.user.is_superuser:
                await db.execute(
                    select(User).where(User.id == auth_context.user.id).with_for_update()
                )
                try:
                    from app.core.quota import enforce_user_daily_quota
                    await enforce_user_daily_quota(db, auth_context.user, config)
                    db.add(user_msg)
                    await db.commit()
                    await db.refresh(user_msg)
                    user_msg_reserved = True
                except HTTPException as quota_err:
                    await websocket.send_json({"type": "error", "message": quota_err.detail})
                    continue
            else:
                db.add(user_msg)
                await db.commit()
                await db.refresh(user_msg)
                user_msg_reserved = True

            # 2. Fetch history
            history_result = await db.execute(
                select(Message)
                .where(Message.conversation_id == conv.id)
                .order_by(Message.created_at.asc())
            )
            past_messages = history_result.scalars().all()
            recent_past = past_messages[:-1]
            message_history = [
                {"sender": m.sender, "content": m.content}
                for m in recent_past[-RECENT_MESSAGES_LIMIT:]
            ]

            # Route AI Provider, Model, and Token Caps based on user tier (VIP vs Free / Guest)
            is_vip = not auth_context.is_guest and getattr(auth_context.user, "is_premium", False)
            tier_policy = ConversationUsagePolicy.get_tier_policy(is_vip, config)
            max_output_tokens = tier_policy["max_output_tokens"]

            if is_vip:
                provider = config.vip_user_provider or "gemini"
                model_name = config.vip_user_model or "gemini-3.6-flash"
            else:
                provider = config.free_user_provider or "gemini"
                model_name = config.free_user_model or "gemini-3.6-flash"

            # Build personalized system prompt with user context
            user_display_name = "friend" if auth_context.is_guest else (auth_context.user.full_name or auth_context.user.email or "friend")
            personalized_system_prompt = (
                f"{conv.character.system_prompt}\n\n"
                f"User Context: You are chatting with {user_display_name}. "
                f"Address them by their name ({user_display_name}) naturally when appropriate."
            )

            # 3. Stream AI response chunks token-by-token over WebSocket
            full_chunks = []
            try:
                async for chunk in generate_companion_ai_response_stream(
                    provider=provider,
                    model_name=model_name,
                    system_prompt=personalized_system_prompt,
                    character_name=conv.character.name,
                    message_history=message_history,
                    user_message=user_text,
                    memory_summary=conv.summary,
                    config=config,
                    max_output_tokens=max_output_tokens,
                ):
                    full_chunks.append(chunk)
                    await websocket.send_json({"type": "chunk", "content": chunk})
            except Exception as stream_err:
                # Revert reserved message & guest quota on provider failure
                if user_msg_reserved:
                    try:
                        await db.delete(user_msg)
                        if auth_context.is_guest and auth_context.guest_session:
                            auth_context.guest_session.ai_replies_used = max(0, auth_context.guest_session.ai_replies_used - 1)
                        await db.commit()
                    except Exception:
                        pass

                err_msg = str(stream_err)
                if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                    clean_error = "AI service quota temporarily exhausted. Please wait a moment and try again."
                else:
                    clean_error = f"AI service error: {err_msg}"

                await websocket.send_json({"type": "error", "message": clean_error})
                continue

            full_response = "".join(full_chunks)
            if not full_response:
                await websocket.send_json({"type": "error", "message": "Received empty response from AI service."})
                continue

            in_tokens = (len(user_text) + len(conv.character.system_prompt)) // 4
            out_tokens = len(full_response) // 4
            tot_tokens = in_tokens + out_tokens
            cost = calculate_ai_cost(model_name, in_tokens, out_tokens)

            assistant_msg = Message(
                conversation_id=conv.id,
                sender="assistant",
                content=full_response,
                tokens_used=tot_tokens,
                input_tokens=in_tokens,
                output_tokens=out_tokens,
                model_used=model_name,
                cost_usd=cost,
            )
            db.add(assistant_msg)

            conv.updated_at = datetime.now(timezone.utc)
            await db.commit()

            # 5. Send completion frame
            await websocket.send_json(
                {
                    "type": "done",
                    "message_id": str(assistant_msg.id),
                    "full_content": full_response,
                    "tokens_used": tot_tokens,
                }
            )

    except WebSocketDisconnect:
        pass
