import json
import uuid
from datetime import datetime, timezone
from typing import Optional
import jwt
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db
from app.core.config import settings
from app.models.character import Character
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.schemas.token import TokenPayload
from app.services.gemini import generate_companion_response_stream

router = APIRouter()


async def get_ws_user(token: Optional[str], db: AsyncSession) -> Optional[User]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        token_data = TokenPayload(**payload)
        if token_data.sub is None:
            return None
        user_id = uuid.UUID(token_data.sub)
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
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

    user = await get_ws_user(token, db)
    if not user:
        await websocket.send_json({"type": "error", "message": "Authentication failed"})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Fetch conversation & character
    result = await db.execute(
        select(Conversation)
        .options(selectinload(Conversation.character))
        .where(Conversation.id == conversation_id, Conversation.user_id == user.id)
    )
    conv = result.scalar_one_or_none()
    if not conv or not conv.character:
        await websocket.send_json({"type": "error", "message": "Conversation not found"})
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

            # 1. Save user message
            user_msg = Message(
                conversation_id=conv.id,
                sender="user",
                content=user_text,
                tokens_used=0,
            )
            db.add(user_msg)
            await db.commit()

            # 2. Fetch history
            history_result = await db.execute(
                select(Message)
                .where(Message.conversation_id == conv.id)
                .order_by(Message.created_at.asc())
            )
            past_messages = history_result.scalars().all()
            message_history = [
                {"sender": m.sender, "content": m.content}
                for m in past_messages[:-1]
            ]

            # 3. Stream Gemini response chunks token-by-token over WebSocket
            full_chunks = []
            async for chunk in generate_companion_response_stream(
                system_prompt=conv.character.system_prompt,
                character_name=conv.character.name,
                message_history=message_history,
                user_message=user_text,
            ):
                full_chunks.append(chunk)
                await websocket.send_json({"type": "chunk", "content": chunk})

            full_response = "".join(full_chunks)
            estimated_tokens = (len(user_text) + len(full_response)) // 4

            # 4. Save assistant response
            assistant_msg = Message(
                conversation_id=conv.id,
                sender="assistant",
                content=full_response,
                tokens_used=estimated_tokens,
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
                    "tokens_used": estimated_tokens,
                }
            )

    except WebSocketDisconnect:
        pass
