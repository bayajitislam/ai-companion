import logging
import os
from typing import Any, Dict, List, Optional
import firebase_admin
from firebase_admin import credentials, messaging
from app.core.config import settings

logger = logging.getLogger(__name__)

_firebase_app: Optional[firebase_admin.App] = None


def get_firebase_credentials_path() -> Optional[str]:
    creds_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase_credentials.json")
    if os.path.isabs(creds_path):
        return creds_path if os.path.exists(creds_path) else None
    
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    full_path = os.path.join(base_dir, creds_path)
    return full_path if os.path.exists(full_path) else None


def is_firebase_configured() -> bool:
    return get_firebase_credentials_path() is not None


def _init_firebase_admin() -> Optional[firebase_admin.App]:
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app

    creds_file = get_firebase_credentials_path()
    if not creds_file:
        return None

    try:
        if not firebase_admin._apps:
            cred = credentials.Certificate(creds_file)
            _firebase_app = firebase_admin.initialize_app(cred)
        else:
            _firebase_app = firebase_admin.get_app()
        return _firebase_app
    except Exception as e:
        logger.error(f"Failed to initialize Firebase Admin SDK: {e}")
        return None


async def send_fcm_notification(
    fcm_token: str,
    title: str,
    body: str,
    data_payload: Optional[Dict[str, str]] = None,
) -> bool:
    """Send FCM Push Notification to a single device token using Firebase Admin SDK."""
    if not fcm_token or not fcm_token.strip():
        return False

    app = _init_firebase_admin()
    data = {k: str(v) for k, v in (data_payload or {}).items()}

    if app and not fcm_token.startswith("fcm_token_device_"):
        try:
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body,
                ),
                data=data,
                token=fcm_token,
                android=messaging.AndroidConfig(
                    priority="high",
                    notification=messaging.AndroidNotification(
                        sound="default",
                        priority="high",
                        default_sound=True,
                    ),
                ),
                apns=messaging.APNSConfig(
                    payload=messaging.APNSPayload(
                        aps=messaging.Aps(
                            sound="default",
                            content_available=True,
                        ),
                    ),
                ),
            )
            response = messaging.send(message, app=app)
            logger.info(f"[LIVE FCM DISPATCH SUCCESS] Token ...{fcm_token[-8:]} — Response ID: {response}")
            return True
        except Exception as e:
            err_msg = str(e)
            logger.warning(f"[FCM DISPATCH FAILED] Token ...{fcm_token[-8:]}: {err_msg}")
            # If the token is no longer registered, invalid, or belongs to an uninstalled app, prune it from DB
            if any(k in err_msg for k in ("NotRegistered", "not-found", "invalid-argument", "SenderIdMismatch", "registration-token-not-registered")):
                try:
                    from app.db.session import AsyncSessionLocal
                    from app.models.user import User
                    from sqlalchemy import update
                    async with AsyncSessionLocal() as db_session:
                        await db_session.execute(
                            update(User).where(User.fcm_token == fcm_token).values(fcm_token=None)
                        )
                        await db_session.commit()
                        logger.info(f"[FCM AUTO-PRUNE] Cleared invalid token ...{fcm_token[-8:]} from database.")
                except Exception as prune_err:
                    logger.debug(f"[FCM AUTO-PRUNE ERROR] Could not clear token: {prune_err}")
            return False
    else:
        logger.info(f"[SIMULATED FCM DISPATCH] Token ...{fcm_token[-8:]}: title='{title}'")
        return True


async def broadcast_fcm_notification(
    fcm_tokens: List[str],
    title: str,
    body: str,
    target_screen: str = "/chats",
    campaign_id: Optional[str] = None,
) -> int:
    """Broadcast custom campaign push notification to a batch of active FCM device tokens."""
    if not fcm_tokens:
        return 0

    successful_count = 0
    data_payload = {
        "click_action": "FLUTTER_NOTIFICATION_CLICK",
        "target_screen": target_screen,
        "campaign_id": campaign_id or "",
    }

    for token in fcm_tokens:
        sent = await send_fcm_notification(
            fcm_token=token,
            title=title,
            body=body,
            data_payload=data_payload,
        )
        if sent:
            successful_count += 1

    return successful_count
