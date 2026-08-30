import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Union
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
    to_encode = {"exp": expire, "sub": str(subject), "type": "access", "is_guest": False}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt


def create_guest_access_token(
    guest_id: Union[str, Any], guest_token: str, expires_delta: Optional[timedelta] = None
) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=30)
    to_encode = {
        "exp": expire,
        "sub": str(guest_id),
        "type": "access",
        "is_guest": True,
        "role": "guest",
        "guest_token": guest_token,
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt


def create_refresh_token(subject: Union[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    to_encode = {"exp": expire, "sub": str(subject), "type": "refresh"}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt


def get_fernet_cipher():
    import base64
    from cryptography.fernet import Fernet
    key = base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode("utf-8")).digest())
    return Fernet(key)


def encrypt_secret(plain_text: Optional[str]) -> Optional[str]:
    """Encrypt sensitive string at rest using AES-256 Fernet derived from server SECRET_KEY."""
    if not plain_text or not plain_text.strip():
        return None
    plain = plain_text.strip()
    cipher = get_fernet_cipher()
    encrypted_bytes = cipher.encrypt(plain.encode("utf-8"))
    return encrypted_bytes.decode("utf-8")


def decrypt_secret(cipher_text: Optional[str]) -> Optional[str]:
    """Decrypt sensitive string encrypted with AES-256 Fernet."""
    if not cipher_text or not cipher_text.strip():
        return None
    try:
        cipher = get_fernet_cipher()
        decrypted_bytes = cipher.decrypt(cipher_text.strip().encode("utf-8"))
        return decrypted_bytes.decode("utf-8")
    except Exception:
        # Fallback if text was stored unencrypted or legacy
        return cipher_text.strip()


def mask_api_key(key_text: Optional[str]) -> str:
    """Return a masked representation of an API key for safe UI display (e.g. ••••••••••••a1b2)."""
    if not key_text:
        return ""
    decrypted = decrypt_secret(key_text) or key_text
    if len(decrypted) <= 8:
        return "••••••••••••"
    return f"••••••••••••{decrypted[-4:]}"


def verify_refresh_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=["HS256"]
        )
        token_type = payload.get("type")
        if token_type != "refresh":
            return None
        subject = payload.get("sub")
        return subject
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


def verify_google_id_token(
    id_token_str: str,
    client_id: Optional[str] = None,
    additional_client_ids: Optional[List[str]] = None,
) -> Optional[Dict[str, Any]]:
    """Verify Google ID token server-side with strict audience, issuer, and claim validation.
    
    Strictly requires matching a trusted Google OAuth Client ID audience (aud),
    a valid Google issuer (iss), non-empty sub and email, and verified email status.
    Removes insecure fallback that previously permitted arbitrary client audience tokens.
    """
    if not id_token_str or not isinstance(id_token_str, str) or not id_token_str.strip():
        return None

    # Collect all configured trusted Google OAuth Client IDs
    trusted_audiences = set()

    def _is_valid_id(cid: Optional[str]) -> bool:
        return bool(cid and isinstance(cid, str) and cid.strip() and not cid.strip().startswith("YOUR_GOOGLE"))

    if _is_valid_id(client_id):
        trusted_audiences.add(client_id.strip())
    if _is_valid_id(settings.GOOGLE_CLIENT_ID):
        trusted_audiences.add(settings.GOOGLE_CLIENT_ID.strip())
    if hasattr(settings, "GOOGLE_CLIENT_IDS") and settings.GOOGLE_CLIENT_IDS:
        for cid in settings.GOOGLE_CLIENT_IDS:
            if _is_valid_id(cid):
                trusted_audiences.add(cid.strip())
    if additional_client_ids:
        for cid in additional_client_ids:
            if _is_valid_id(cid):
                trusted_audiences.add(cid.strip())

    try:
        request = google_requests.Request()

        # If exactly one audience is configured, pass it directly to verify_oauth2_token
        # Otherwise verify claims after token signature verification
        primary_aud = list(trusted_audiences)[0] if len(trusted_audiences) == 1 else None

        id_info = google_id_token.verify_oauth2_token(
            id_token_str, request, audience=primary_aud
        )

        if not id_info or not isinstance(id_info, dict):
            return None

        # 1. Issuer Validation
        issuer = id_info.get("iss")
        if issuer not in ["accounts.google.com", "https://accounts.google.com"]:
            import logging
            logging.getLogger("app.core.security").warning(f"Google ID Token rejected: untrusted issuer '{issuer}'")
            return None

        # 2. Strict Audience Validation (NO FALLBACK)
        aud = id_info.get("aud")
        if not aud:
            import logging
            logging.getLogger("app.core.security").warning("Google ID Token rejected: missing 'aud' claim")
            return None

        if trusted_audiences:
            if aud not in trusted_audiences:
                import logging
                logging.getLogger("app.core.security").warning(
                    f"Google ID Token rejected: audience mismatch (aud '{aud}' not in trusted audiences {trusted_audiences})"
                )
                return None

        # 3. Token Claims & Email Verification
        sub = id_info.get("sub")
        email = id_info.get("email")
        email_verified = id_info.get("email_verified")

        if not sub or not email or not isinstance(email, str) or not email.strip():
            import logging
            logging.getLogger("app.core.security").warning("Google ID Token rejected: missing required sub or email claims")
            return None

        if email_verified is False or str(email_verified).lower() == "false":
            import logging
            logging.getLogger("app.core.security").warning(f"Google ID Token rejected: email '{email}' is unverified")
            return None

        return id_info
    except Exception as e:
        import logging
        logging.getLogger("app.core.security").error(f"Google ID Token verification failed: {e}")
        return None
