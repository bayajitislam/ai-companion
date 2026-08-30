import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import AsyncGenerator, Optional
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.models.config import AppConfig
from app.models.guest import GuestSession
from app.models.user import User
from app.schemas.token import TokenPayload

security_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    is_guest: bool
    user: Optional[User] = None
    guest_session: Optional[GuestSession] = None
    role_tier: str = "guest"  # "guest" | "regular" | "premium" | "superuser"
    guest_token: Optional[str] = None


async def get_current_auth_context(
    db: AsyncSession = Depends(get_db),
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
) -> AuthContext:
    """Core Authentication Context dependency for both Guest & Registered users."""
    if not auth or not auth.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = auth.credentials

    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=["HS256"]
        )
        if payload.get("type") != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type. Access token required.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        token_data = TokenPayload(**payload)
        if token_data.sub is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except (jwt.PyJWTError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 1. Handle Guest JWT Token
    if token_data.is_guest or payload.get("is_guest") is True:
        try:
            guest_id = uuid.UUID(token_data.sub)
        except (ValueError, TypeError):
            guest_id = None

        guest_session = None
        if guest_id:
            result = await db.execute(select(GuestSession).where(GuestSession.id == guest_id))
            guest_session = result.scalar_one_or_none()

        return AuthContext(
            is_guest=True,
            guest_session=guest_session,
            role_tier="guest",
            guest_token=token_data.guest_token or payload.get("guest_token"),
        )

    # 2. Handle Registered User JWT Token
    try:
        user_id = uuid.UUID(token_data.sub)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID format",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or session has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is inactive or disabled."
        )

    # Auto-downgrade expired VIP subscription
    now_utc = datetime.now(timezone.utc)
    if user.is_premium and user.premium_until:
        prem_until = user.premium_until
        if prem_until.tzinfo is None:
            prem_until = prem_until.replace(tzinfo=timezone.utc)
        if now_utc > prem_until:
            user.is_premium = False
            await db.commit()
            await db.refresh(user)

    # Calculate role_tier
    if user.is_superuser:
        role_tier = "superuser"
    elif user.is_premium:
        role_tier = "premium"
    else:
        role_tier = "regular"

    return AuthContext(
        is_guest=False,
        user=user,
        role_tier=role_tier,
    )


async def get_optional_current_auth_context(
    db: AsyncSession = Depends(get_db),
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
) -> Optional[AuthContext]:
    """Returns AuthContext if Bearer token provided, else None."""
    if not auth or not auth.credentials:
        return None
    return await get_current_auth_context(db=db, auth=auth)


async def get_optional_current_user(
    db: AsyncSession = Depends(get_db),
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
) -> Optional[User]:
    ctx = await get_optional_current_auth_context(db=db, auth=auth)
    if ctx and not ctx.is_guest and ctx.user:
        return ctx.user
    return None


async def get_current_user(
    ctx: AuthContext = Depends(get_current_auth_context),
) -> User:
    """Dependency enforcing a registered user account. Throws 403 REGISTRATION_REQUIRED for guests."""
    if ctx.is_guest or not ctx.user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration required to access this feature. Please register or log in to continue.",
            headers={"X-Error-Code": "REGISTRATION_REQUIRED"},
        )
    return ctx.user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is inactive or disabled."
        )
    return current_user


async def get_current_admin_user(
    current_user: User = Depends(get_current_active_user),
) -> User:
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user doesn't have enough privileges",
        )
    return current_user


_config_cache: Optional[AppConfig] = None
_config_fetched_at: float = 0.0
_CONFIG_TTL_SECONDS: float = 30.0


async def get_system_config(db: AsyncSession = Depends(get_db)) -> AppConfig:
    """Shared FastAPI dependency: fetch the singleton AppConfig row (id=1) with in-memory TTL caching."""
    global _config_cache, _config_fetched_at

    now = time.monotonic()
    if _config_cache is not None and (now - _config_fetched_at) < _CONFIG_TTL_SECONDS:
        return _config_cache

    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db.add(config)
        await db.commit()
        await db.refresh(config)

    _config_cache = config
    _config_fetched_at = now
    return config


def invalidate_system_config_cache() -> None:
    """Invalidate cached system config immediately (e.g. after admin updates settings)."""
    global _config_cache, _config_fetched_at
    _config_cache = None
    _config_fetched_at = 0.0
