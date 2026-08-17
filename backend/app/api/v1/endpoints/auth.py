from datetime import datetime, timedelta, timezone
from typing import Any, Union
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, get_db
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    generate_otp_code,
    get_password_hash,
    verify_google_id_token,
    verify_password,
    verify_refresh_token,
)
from app.models.config import AppConfig
from app.models.user import User
from app.schemas.token import GoogleAuthRequest, RefreshTokenRequest, Token
from app.schemas.user import (
    ForgotPasswordRequest,
    OTPRequest,
    OTPVerify,
    ResetPasswordRequest,
    UserCreate,
    UserLogin,
    UserResponse,
)
from app.services.email import send_otp_email

router = APIRouter()


def ensure_utc(dt: datetime) -> datetime:
    if dt is None:
        return dt
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


async def get_system_config(db: AsyncSession) -> AppConfig:
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db.add(config)
        await db.commit()
        await db.refresh(config)
    return config


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def register_user(
    request: Request,
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Register a new user account."""
    clean_email = user_in.email.strip().lower()
    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists.",
        )

    signup_guest_session_id = None
    guest_session = None
    if user_in.guest_token:
        from app.api.v1.endpoints.guest import hash_guest_token
        from app.models.guest import GuestSession
        token_hash = hash_guest_token(user_in.guest_token)
        sess_res = await db.execute(
            select(GuestSession).where(GuestSession.guest_token_hash == token_hash)
        )
        guest_session = sess_res.scalar_one_or_none()
        if guest_session:
            signup_guest_session_id = guest_session.id

    user = User(
        email=clean_email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        is_verified=False,
        signup_guest_session_id=signup_guest_session_id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    if guest_session:
        now = datetime.now(timezone.utc)
        guest_session.converted_user_id = user.id
        guest_session.converted_at = now
        from app.models.guest import AnalyticsEvent
        analytics_ev = AnalyticsEvent(
            event_name="guest_converted_to_registered_user",
            guest_session_id=guest_session.id,
            user_id=user.id,
            created_at=now,
        )
        db.add(analytics_ev)
        await db.commit()

    return user


@router.post("/login", response_model=Token)
@limiter.limit("20/minute")
async def login(
    request: Request,
    body: UserLogin,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Authenticate user with email and password."""
    clean_email = body.email.strip().lower()
    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is inactive.",
        )

    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/login/access-token", response_model=Token)
@limiter.limit("20/minute")
async def login_access_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> Any:
    """OAuth2 compatible token login for Swagger UI Authorize button."""
    clean_email = form_data.username.strip().lower()
    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is inactive.",
        )

    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/refresh", response_model=Token)
async def refresh_access_token(
    body: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Exchange a valid refresh token for new access and refresh tokens."""
    user_id_str = verify_refresh_token(body.refresh_token)
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    import uuid
    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token payload.",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with token is inactive or no longer exists.",
        )

    new_access_token = create_access_token(subject=user.id)
    new_refresh_token = create_refresh_token(subject=user.id)
    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }


@router.post("/google", response_model=Token)
async def google_login(
    body: GoogleAuthRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Authenticate or register user using Google ID Token sent from Flutter or Web client."""
    config = await get_system_config(db)
    google_client_id = config.google_client_id if config and config.google_client_id else None

    google_user = verify_google_id_token(body.id_token, google_client_id)
    if not google_user or "email" not in google_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired Google ID Token.",
        )

    email = google_user["email"].strip().lower()
    google_id = google_user.get("sub")
    full_name = google_user.get("name")

    result = await db.execute(select(User).where(func.lower(User.email) == email))
    user = result.scalar_one_or_none()

    # Check if this email matches FIRST_SUPERUSER_EMAIL from environment settings
    first_superuser_email = settings.FIRST_SUPERUSER_EMAIL.strip().lower() if settings.FIRST_SUPERUSER_EMAIL else ""
    is_initial_superuser = (email == first_superuser_email)

    if not user:
        import secrets
        random_pwd = secrets.token_hex(16)
        user = User(
            email=email,
            hashed_password=get_password_hash(random_pwd),
            full_name=full_name,
            google_id=google_id,
            is_verified=True,
            is_superuser=is_initial_superuser,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    else:
        if not user.google_id:
            user.google_id = google_id
        user.is_verified = True
        if is_initial_superuser:
            user.is_superuser = True
        await db.commit()

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is inactive.",
        )

    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Fetch current user account details including superuser & VIP status."""
    return current_user


@router.post("/request-otp")
@limiter.limit("5/minute")
async def request_email_otp(
    request: Request,
    body: OTPRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Request a 6-digit email OTP verification code."""
    clean_email = body.email.strip().lower()
    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found.",
        )

    otp_code = generate_otp_code()
    now_utc = datetime.now(timezone.utc)
    user.otp_code = otp_code
    user.otp_expires_at = now_utc + timedelta(minutes=10)
    await db.commit()

    config = await get_system_config(db)
    email_sent = await send_otp_email(
        to_email=user.email,
        otp_code=otp_code,
        config=config,
    )

    if not email_sent:
        return {
            "message": "OTP generated. (SMTP disabled/unconfigured in dev environment).",
            "debug_otp": otp_code,
        }

    return {"message": "Verification OTP code sent to your email address."}


@router.post("/verify-otp")
async def verify_email_otp(
    body: OTPVerify,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Verify email OTP code to activate user account."""
    clean_email = body.email.strip().lower()
    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    user = result.scalar_one_or_none()

    if not user or not user.otp_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or missing OTP code.",
        )

    now_utc = datetime.now(timezone.utc)
    otp_exp = ensure_utc(user.otp_expires_at)

    if user.otp_code != body.otp_code.strip() or (otp_exp and now_utc > otp_exp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP code.",
        )

    user.is_verified = True
    user.otp_code = None
    user.otp_expires_at = None
    await db.commit()

    return {"message": "Email address verified successfully."}


@router.post("/forgot-password")
@limiter.limit("5/minute")
async def forgot_password(
    request: Request,
    body: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Initiate password reset via OTP."""
    return await request_email_otp(request=request, body=OTPRequest(email=body.email), db=db)


@router.post("/reset-password")
async def reset_password(
    body: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Reset password using verified OTP."""
    clean_email = body.email.strip().lower()
    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    user = result.scalar_one_or_none()

    if not user or not user.otp_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset request.",
        )

    now_utc = datetime.now(timezone.utc)
    otp_exp = ensure_utc(user.otp_expires_at)

    if user.otp_code != body.otp_code.strip() or (otp_exp and now_utc > otp_exp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP code.",
        )

    user.hashed_password = get_password_hash(body.new_password)
    user.otp_code = None
    user.otp_expires_at = None
    await db.commit()

    return {"message": "Password reset successfully. You may now log in."}
