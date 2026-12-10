from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    AuthContext,
    get_current_active_user,
    get_current_auth_context,
    get_db,
    get_system_config,
)
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    generate_otp_code,
    get_password_hash,
    hash_otp,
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
    UserRegisterResponse,
    UserResponse,
    UserUpdate,
)
from app.services.email import is_reserved_or_non_deliverable_email, send_otp_email

router = APIRouter()


def ensure_utc(dt: datetime) -> datetime:
    if dt is None:
        return dt
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


async def check_and_handle_deletion_grace_period(db: AsyncSession, user: User) -> None:
    """If user requested account deletion, check 30-day window. Auto-restore if within 30 days, else purge."""
    if user.deletion_scheduled_at:
        now_utc = datetime.now(timezone.utc)
        deletion_scheduled = ensure_utc(user.deletion_scheduled_at)
        time_elapsed = now_utc - deletion_scheduled
        if time_elapsed <= timedelta(days=30):
            # User logged back in within 30 days! Restore account seamlessly!
            user.deletion_scheduled_at = None
            user.is_active = True
            await db.commit()
        else:
            # Expired > 30 days! Purge user data permanently and log email
            from app.services.user_cleanup import purge_user_account_permanently
            await purge_user_account_permanently(db, user)
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Your 30-day account deletion grace period has expired. Account was permanently deleted.",
            )





@router.post("/register", response_model=UserRegisterResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def register_user(
    request: Request,
    user_in: UserCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Register a new user account and send verification code."""
    if len(user_in.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long."
        )

    clean_email = user_in.email.strip().lower()
    if (settings.ENVIRONMENT or "").strip().lower() in ["production", "prod"] and is_reserved_or_non_deliverable_email(clean_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid, deliverable email address.",
        )

    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    existing_user = result.scalar_one_or_none()

    otp_code = generate_otp_code()
    now_utc = datetime.now(timezone.utc)
    hashed_otp = hash_otp(otp_code)
    otp_exp = now_utc + timedelta(minutes=10)

    if existing_user:
        if existing_user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this email already exists.",
            )
        # Unverified user registering again -> update password/info and resend code
        existing_user.hashed_password = get_password_hash(user_in.password)
        if user_in.full_name:
            existing_user.full_name = user_in.full_name
        existing_user.otp_code = hashed_otp
        existing_user.otp_expires_at = otp_exp
        await db.commit()
        await db.refresh(existing_user)

        config = await get_system_config(db)
        background_tasks.add_task(send_otp_email, to_email=existing_user.email, otp_code=otp_code, config=config)
        return {"message": "A 6-digit verification code has been sent to your email address. Please verify your account."}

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
        otp_code=hashed_otp,
        otp_expires_at=otp_exp,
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

    config = await get_system_config(db)
    background_tasks.add_task(send_otp_email, to_email=user.email, otp_code=otp_code, config=config)

    return {"message": "A 6-digit verification code has been sent to your email address. Please verify your account."}


@router.post(
    "/login",
    response_model=Token,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/json": {
                    "schema": UserLogin.model_json_schema()
                },
                "application/x-www-form-urlencoded": {
                    "schema": UserLogin.model_json_schema()
                },
                "multipart/form-data": {
                    "schema": UserLogin.model_json_schema()
                },
            },
        }
    },
)
@limiter.limit("20/minute")
async def login(
    request: Request,
    background_tasks: BackgroundTasks,
    body: Optional[UserLogin] = None,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Authenticate user with email and password supporting JSON, Form, and Multipart formats."""
    content_type = request.headers.get("content-type", "")
    email = None
    password = None

    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        form_data = await request.form()
        email = form_data.get("email") or form_data.get("username")
        password = form_data.get("password")
    elif body:
        email = body.email
        password = body.password
    else:
        try:
            json_data = await request.json()
            email = json_data.get("email") or json_data.get("username")
            password = json_data.get("password")
        except Exception:
            pass

    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Email and password are required.",
        )

    clean_email = str(email).strip().lower()
    result = await db.execute(select(User).where(func.lower(User.email) == clean_email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(str(password), user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password.",
        )

    if not user.is_verified:
        otp_code = generate_otp_code()
        now_utc = datetime.now(timezone.utc)
        user.otp_code = hash_otp(otp_code)
        user.otp_expires_at = now_utc + timedelta(minutes=10)
        await db.commit()

        config = await get_system_config(db)
        background_tasks.add_task(send_otp_email, to_email=user.email, otp_code=otp_code, config=config)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You need to activate your account. Please verify your email code.",
        )

    await check_and_handle_deletion_grace_period(db, user)

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is inactive.",
        )

    # Convert guest session on login if guest_token is provided or in request body
    guest_token_val = body.guest_token if body else None
    if not guest_token_val:
        try:
            json_data = await request.json()
            guest_token_val = json_data.get("guest_token")
        except Exception:
            pass

    if guest_token_val:
        from app.api.v1.endpoints.guest import hash_guest_token
        from app.models.guest import AnalyticsEvent, GuestSession
        token_hash = hash_guest_token(guest_token_val)
        sess_res = await db.execute(
            select(GuestSession).where(GuestSession.guest_token_hash == token_hash)
        )
        guest_session = sess_res.scalar_one_or_none()
        if guest_session:
            now = datetime.now(timezone.utc)
            if not guest_session.converted_user_id:
                guest_session.converted_user_id = user.id
                guest_session.converted_at = now
            analytics_ev = AnalyticsEvent(
                event_name="returning_user_logged_in",
                guest_session_id=guest_session.id,
                user_id=user.id,
                created_at=now,
            )
            db.add(analytics_ev)
            await db.commit()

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

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You need to activate your account. Please verify your email code.",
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
    config = await get_system_config(db)
    google_client_id = (config and config.google_client_id and config.google_client_id.strip()) or settings.GOOGLE_CLIENT_ID or None

    google_user = verify_google_id_token(body.id_token, google_client_id)
    if not google_user or "email" not in google_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired Google ID Token.",
        )

    email = google_user["email"].strip().lower()
    google_id = google_user.get("sub")
    full_name = google_user.get("name")
    picture_url = google_user.get("picture")

    # Locate guest session if guest_token is provided
    signup_guest_session_id = None
    guest_session = None
    if body.guest_token:
        from app.api.v1.endpoints.guest import hash_guest_token
        from app.models.guest import GuestSession
        token_hash = hash_guest_token(body.guest_token)
        sess_res = await db.execute(
            select(GuestSession).where(GuestSession.guest_token_hash == token_hash)
        )
        guest_session = sess_res.scalar_one_or_none()
        if guest_session:
            signup_guest_session_id = guest_session.id

    result = await db.execute(select(User).where(func.lower(User.email) == email))
    user = result.scalar_one_or_none()

    # Check if this email matches FIRST_SUPERUSER_EMAIL from environment settings
    first_superuser_email = settings.FIRST_SUPERUSER_EMAIL.strip().lower() if settings.FIRST_SUPERUSER_EMAIL else ""
    is_initial_superuser = (email == first_superuser_email)

    is_new_user = False
    if not user:
        is_new_user = True
        import secrets
        random_pwd = secrets.token_hex(16)
        user = User(
            email=email,
            hashed_password=get_password_hash(random_pwd),
            full_name=full_name,
            avatar_url=picture_url,
            google_id=google_id,
            is_verified=True,
            is_superuser=is_initial_superuser,
            signup_guest_session_id=signup_guest_session_id,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    else:
        if not user.google_id:
            user.google_id = google_id
        if picture_url and not user.avatar_url:
            user.avatar_url = picture_url
        user.is_verified = True
        if is_initial_superuser:
            user.is_superuser = True
        if signup_guest_session_id and not user.signup_guest_session_id:
            user.signup_guest_session_id = signup_guest_session_id
        await db.commit()

    if guest_session:
        now = datetime.now(timezone.utc)
        guest_session.converted_user_id = user.id
        guest_session.converted_at = now
        event_name = "guest_converted_to_registered_user" if is_new_user else "returning_user_logged_in"
        from app.models.guest import AnalyticsEvent
        analytics_ev = AnalyticsEvent(
            event_name=event_name,
            guest_session_id=guest_session.id,
            user_id=user.id,
            created_at=now,
        )
        db.add(analytics_ev)
        await db.commit()

    await check_and_handle_deletion_grace_period(db, user)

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
    ctx: Any = Depends(get_current_auth_context),
) -> Any:
    """Fetch current user account details including superuser, VIP status, and role tier."""
    if ctx.is_guest and ctx.guest_session:
        return UserResponse(
            id=ctx.guest_session.id,
            email="guest@lashara.com",
            full_name="Stranger!",
            is_active=True,
            is_superuser=False,
            is_verified=False,
            is_premium=False,
            is_guest=True,
            role_tier="guest",
            created_at=ctx.guest_session.created_at,
        )
    user = ctx.user
    user.role_tier = ctx.role_tier
    return user


@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    user_in: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> Any:
    """Update profile information (full_name, avatar_url) for authenticated user."""
    if user_in.full_name is not None:
        current_user.full_name = user_in.full_name.strip() if user_in.full_name else None
    if user_in.avatar_url is not None:
        current_user.avatar_url = user_in.avatar_url

    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.post("/request-otp")
@limiter.limit("5/minute")
async def request_email_otp(
    request: Request,
    body: OTPRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Request a 6-digit email OTP verification code."""
    clean_email = body.email.strip().lower()
    result = await db.execute(
        select(User).where(func.lower(User.email) == clean_email).with_for_update()
    )
    user = result.scalar_one_or_none()

    is_forgot_pwd = "forgot-password" in request.url.path

    if not user:
        return {"message": "If an account with that email exists, a verification code has been sent."}

    otp_code = generate_otp_code()
    now_utc = datetime.now(timezone.utc)
    user.otp_code = hash_otp(otp_code)  # Store hash, send raw code to user
    user.otp_expires_at = now_utc + timedelta(minutes=10)
    await db.commit()

    config = await get_system_config(db)
    background_tasks.add_task(send_otp_email, to_email=user.email, otp_code=otp_code, config=config)

    return {"message": "If an account with that email exists, a verification code has been sent."}


@router.post("/verify-otp")
@limiter.limit("10/minute")
async def verify_email_otp(
    request: Request,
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

    if user.otp_code != hash_otp(body.otp_code.strip()) or (otp_exp and now_utc > otp_exp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP code.",
        )

    user.is_verified = True
    user.otp_code = None
    user.otp_expires_at = None
    await db.commit()

    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)

    return {
        "message": "Email address verified successfully.",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/forgot-password")
@limiter.limit("5/minute")
async def forgot_password(
    request: Request,
    body: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Initiate password reset via OTP."""
    return await request_email_otp(request=request, body=OTPRequest(email=body.email), background_tasks=background_tasks, db=db)


@router.post("/reset-password")
@limiter.limit("10/minute")
async def reset_password(
    request: Request,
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

    if user.otp_code != hash_otp(body.otp_code.strip()) or (otp_exp and now_utc > otp_exp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP code.",
        )

    user.hashed_password = get_password_hash(body.new_password)
    user.otp_code = None
    user.otp_expires_at = None
    await db.commit()

    return {"message": "Password reset successfully. You may now log in."}


@router.post("/me/device-token", status_code=status.HTTP_200_OK)
async def register_auth_device_fcm_token(
    payload: dict,
    db: AsyncSession = Depends(get_db),
    auth_ctx: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Alias endpoint for registering or updating device FCM token for authenticated user or guest."""
    token = payload.get("fcm_token")
    enabled = payload.get("push_enabled", True)

    target_user = auth_ctx.user
    if not target_user and auth_ctx.guest_session:
        res = await db.execute(select(User).where(User.id == auth_ctx.guest_session.id))
        target_user = res.scalar_one_or_none()

    if target_user:
        target_user.fcm_token = token
        target_user.push_notifications_enabled = enabled
        await db.commit()
    return {"detail": "Device token updated successfully", "push_enabled": enabled}


@router.delete("/me/device-token", status_code=status.HTTP_200_OK)
async def unregister_auth_device_fcm_token(
    db: AsyncSession = Depends(get_db),
    auth_ctx: AuthContext = Depends(get_current_auth_context),
) -> Any:
    """Alias endpoint for clearing device FCM token on logout."""
    if auth_ctx.user:
        auth_ctx.user.fcm_token = None
        await db.commit()
    return {"detail": "Device token removed successfully"}
