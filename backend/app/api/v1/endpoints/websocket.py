import json
import logging
import time as _time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import jwt
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import AuthContext, get_db, get_system_config
from app.core.config import settings
from app.core.ip_guard import IPGuardMiddleware, get_real_client_ip
from app.models.guest import GuestSession
from app.models.user import User
from app.schemas.token import TokenPayload

logger = logging.getLogger(__name__)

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
        if not user or not user.is_active or user.deletion_scheduled_at is not None:
            return None

        # Real-time VIP expiration check & auto-downgrade
        now = datetime.now(timezone.utc)
        if user.is_premium and user.premium_until and user.premium_until < now:
            user.is_premium = False
            user.premium_until = None
            db.add(user)
            await db.commit()
            await db.refresh(user)

        return AuthContext(is_guest=False, user=user, role_tier="premium" if user.is_premium else "regular")
    except Exception:
        return None


@router.websocket("/conversations/{conversation_id}")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Bidirectional WebSocket route for real-time companion chat & streaming AI responses.
    
    Authentication is done via in-band auth frame only:
    Client must send {"type": "auth", "token": "<jwt>"} as the first message after connecting.
    """
    # Enforce IP ban check on incoming WebSocket connection
    client_ip = get_real_client_ip(websocket)
    if client_ip in IPGuardMiddleware._banned_ips:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()

    auth_context: Optional[AuthContext] = None

    from app.services.conversation_generation_service import ConversationGenerationService
    config = await get_system_config(db)

    MINIMUM_MESSAGE_GAP_SECONDS = 2.0
    last_message_at: float = 0.0

    try:
        while True:
            raw_data = await websocket.receive_text()
            try:
                payload = json.loads(raw_data)
            except Exception:
                await websocket.send_json({"type": "error", "message": "Invalid JSON frame"})
                continue

            # 2. In-band authentication handshake if not yet authenticated
            if not auth_context:
                if payload.get("type") == "auth" or "token" in payload:
                    ws_token = payload.get("token")
                    auth_context = await get_ws_auth_context(ws_token, db)
                    if not auth_context:
                        await websocket.send_json({"type": "error", "message": "Authentication failed"})
                        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                        return
                    await websocket.send_json({"type": "authenticated"})
                    continue
                else:
                    await websocket.send_json({"type": "error", "message": "Authentication required"})
                    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                    return

            # If client sends an additional auth message when already authenticated, acknowledge it
            if payload.get("type") == "auth":
                await websocket.send_json({"type": "authenticated"})
                continue

            user_text = payload.get("content", "").strip()
            if not user_text:
                continue

            # Cooldown enforcement — prevent message spam over WebSocket
            now = _time.monotonic()
            elapsed = now - last_message_at
            if elapsed < MINIMUM_MESSAGE_GAP_SECONDS:
                wait_remaining = round(MINIMUM_MESSAGE_GAP_SECONDS - elapsed, 1)
                await websocket.send_json({
                    "type": "error",
                    "message": f"Please wait {wait_remaining}s before sending another message."
                })
                continue
            last_message_at = now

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
                error_code = http_err.headers.get("X-Error-Code", "ERROR") if http_err.headers else "ERROR"
                await websocket.send_json({"type": "error", "error_code": error_code, "message": http_err.detail})
                continue
            except Exception as stream_err:
                from app.services.telemetry import log_system_error, normalize_ai_user_error

                if not getattr(stream_err, "_telemetry_logged", False):
                    try:
                        user_email = auth_context.user.email if (not auth_context.is_guest and auth_context.user) else None
                        await log_system_error(
                            db=db,
                            error_type="ai_quota_exceeded" if "429" in str(stream_err) or "RESOURCE_EXHAUSTED" in str(stream_err) else "ai_provider_error",
                            severity="critical",
                            source=f"WebSocket Chat ({conversation_id})",
                            message=f"WebSocket AI error: {str(stream_err)}",
                            user_email=user_email,
                        )
                        await db.commit()
                    except Exception:
                        pass

                error_code, clean_error = normalize_ai_user_error(stream_err)
                await websocket.send_json({"type": "error", "error_code": error_code, "message": clean_error})
                continue

            if usage_out.get("status") == "success":
                await websocket.send_json(
                    {
                        "type": "done",
                        "message_id": usage_out.get("message_id", ""),
                        "full_content": usage_out.get("full_content", ""),
                        "tokens_used": usage_out.get("tokens_used", 0),
                        "show_interstitial_ad": usage_out.get("show_interstitial_ad", False),
                        "ad_unit_id": usage_out.get("ad_unit_id"),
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
