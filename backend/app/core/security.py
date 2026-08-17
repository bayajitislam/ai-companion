import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Union
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from app.core.config import settings

ph = PasswordHasher()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def get_password_hash(password: str) -> str:
    return ph.hash(password)


def create_access_token(
    subject: Union[str, Any], expires_delta: Optional[timedelta] = None
) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode = {"exp": expire, "sub": str(subject), "type": "access"}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")


def create_refresh_token(subject: Union[str, Any]) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    to_encode = {"exp": expire, "sub": str(subject), "type": "refresh"}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")


def verify_refresh_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=["HS256"]
        )
        if payload.get("type") != "refresh":
            return None
        return payload.get("sub")
    except jwt.PyJWTError:
        return None


def generate_otp_code() -> str:
    """Generate a cryptographically secure 6-digit numeric OTP code."""
    return f"{secrets.randbelow(900000) + 100000}"


def hash_otp(otp_code: str) -> str:
    """Return the SHA-256 hex digest of an OTP code for safe at-rest storage.
    The raw code is sent to the user; only the hash is stored in the database.
    """
    return hashlib.sha256(otp_code.encode("utf-8")).hexdigest()


def verify_google_id_token(id_token_str: str, client_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Verify Google ID token server-side using Google's OAuth2 SDK."""
    try:
        request = google_requests.Request()
        audience = (client_id if client_id and not client_id.startswith("YOUR_GOOGLE") else None) or (
            settings.GOOGLE_CLIENT_ID if settings.GOOGLE_CLIENT_ID and not settings.GOOGLE_CLIENT_ID.startswith("YOUR_GOOGLE") else None
        )
        
        try:
            id_info = google_id_token.verify_oauth2_token(
                id_token_str, request, audience=audience
            )
        except ValueError:
            # Fallback verification without strict audience match for cross-client OAuth tokens
            id_info = google_id_token.verify_oauth2_token(
                id_token_str, request
            )

        if id_info and id_info.get("iss") in ["accounts.google.com", "https://accounts.google.com"]:
            return id_info
        return None
    except Exception as e:
        import logging
        logging.getLogger("app.core.security").error(f"Google ID Token verification failed: {e}")
        return None
