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

    from app.services.conversation_generation_service import ConversationGenerationService
    config = await get_system_config(db)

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

            idempotency_key = payload.get("idempotency_key")
            usage_out: Dict[str, Any] = {}

            try:
                async for chunk in ConversationGenerationService.generate_response_stream(
                    db=db,
                    auth_context=auth_context,
                    conversation_id=conversation_id,
                    user_message_text=user_text,
                    idempotency_key=idempotency_key,
                    config=config,
                    usage_out=usage_out,
                ):
                    await websocket.send_json({"type": "chunk", "content": chunk})
            except HTTPException as http_err:
                await websocket.send_json({"type": "error", "message": http_err.detail})
                continue
            except Exception as stream_err:
                err_msg = str(stream_err)
                if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                    clean_error = "AI service quota temporarily exhausted. Please wait a moment and try again."
                else:
                    clean_error = f"AI service error: {err_msg}"
                await websocket.send_json({"type": "error", "message": clean_error})
                continue

            if usage_out.get("status") == "success":
                await websocket.send_json(
                    {
                        "type": "done",
                        "message_id": usage_out.get("message_id", ""),
                        "full_content": usage_out.get("full_content", ""),
                        "tokens_used": usage_out.get("tokens_used", 0),
                    }
                )
    except WebSocketDisconnect:
        logger.info(f"WebSocket client disconnected for conversation {conversation_id}")
    except Exception as e:
        logger.error(f"WebSocket session unexpected error: {e}")
        try:
            await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        except Exception:
            pass
