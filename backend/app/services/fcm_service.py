import logging
import os
from typing import Any, Dict, List, Optional

try:
    import firebase_admin
    from firebase_admin import credentials, messaging
except ImportError:
    firebase_admin = None  # type: ignore
    credentials = None  # type: ignore
    messaging = None  # type: ignore

from app.core.config import settings

logger = logging.getLogger(__name__)

_firebase_app: Optional[Any] = None



import json

def _get_firebase_credential_object() -> Optional[Any]:
    """Load Firebase credentials from JSON environment variable or local file."""
    if credentials is None:
        return None

    # Option 1: Direct JSON content in environment variable (Ideal for Railway / Cloud deployment)
    json_env = os.getenv("FIREBASE_CREDENTIALS_JSON")
    if json_env and json_env.strip():
        try:
            parsed = json.loads(json_env.strip())
            return credentials.Certificate(parsed)
        except Exception as e:
            logger.error(f"Failed to parse FIREBASE_CREDENTIALS_JSON: {e}")

    # Option 2: Local JSON file path
    creds_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase_credentials.json")
    if os.path.isabs(creds_path) and os.path.exists(creds_path):
        return credentials.Certificate(creds_path)

    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    full_path = os.path.join(base_dir, creds_path)
    if os.path.exists(full_path):
        return credentials.Certificate(full_path)

    return None


def is_firebase_configured() -> bool:
    if os.getenv("FIREBASE_CREDENTIALS_JSON"):
        return True
    creds_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase_credentials.json")
    if os.path.isabs(creds_path) and os.path.exists(creds_path):
        return True
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.exists(os.path.join(base_dir, creds_path))


def _init_firebase_admin() -> Optional[Any]:
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app

    if firebase_admin is None or credentials is None:
        logger.warning("firebase_admin package is not installed.")
        return None

    cred = _get_firebase_credential_object()
    if not cred:
        return None

    try:
        if not firebase_admin._apps:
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
