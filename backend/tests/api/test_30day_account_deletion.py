import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.deleted_user_email import DeletedUserEmail
from app.models.user import User
from app.services.user_cleanup import purge_all_expired_deleted_accounts, purge_user_account_permanently


@pytest.mark.asyncio
async def test_delete_account_schedules_30day_grace_period(client: AsyncClient, db_session):
    """Verify DELETE /api/v1/me sets deletion_scheduled_at and soft-deletes the user."""
    user = User(email="softdelete@example.com", hashed_password="pw", is_active=True, is_verified=True)
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.delete("/api/v1/me", headers=headers)
    assert res.status_code == 200
    data = res.json()
    res_text = data.get("detail") or data.get("message") or ""
    assert "scheduled" in res_text.lower()

    await db_session.refresh(user)
    assert user.is_active is False
    assert user.deletion_scheduled_at is not None


@pytest.mark.asyncio
async def test_login_within_30days_restores_account(client: AsyncClient, db_session):
    """Verify user logging in within 30 days of deletion request automatically restores their account and data."""
    now_utc = datetime.now(timezone.utc)
    user = User(
        email="restore_me@example.com",
        hashed_password="pw",
        is_active=False,
        is_verified=True,
        deletion_scheduled_at=now_utc - timedelta(days=5),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    from app.core.security import get_password_hash
    user.hashed_password = get_password_hash("password123")
    await db_session.commit()

    res = await client.post("/api/v1/auth/login", json={"email": "restore_me@example.com", "password": "password123"})
    assert res.status_code == 200
    assert "access_token" in res.json()

    await db_session.refresh(user)
    assert user.is_active is True
    assert user.deletion_scheduled_at is None


@pytest.mark.asyncio
async def test_login_after_30days_purges_account_and_records_email(client: AsyncClient, db_session):
    """Verify attempting to log in after 30 days past deletion request permanently purges data and archives email."""
    now_utc = datetime.now(timezone.utc)
    user = User(
        email="expired_del@example.com",
        hashed_password="pw",
        is_active=False,
        is_verified=True,
        deletion_scheduled_at=now_utc - timedelta(days=32),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    from app.core.security import get_password_hash
    user.hashed_password = get_password_hash("password123")
    await db_session.commit()

    res = await client.post("/api/v1/auth/login", json={"email": "expired_del@example.com", "password": "password123"})
    assert res.status_code == 400
    assert "expired" in res.json()["detail"].lower()

    # User should be permanently purged from users table
    user_res = await db_session.execute(select(User).where(User.email == "expired_del@example.com"))
    assert user_res.scalar_one_or_none() is None

    # Email should be silently recorded in deleted_user_emails
    del_res = await db_session.execute(select(DeletedUserEmail).where(DeletedUserEmail.email == "expired_del@example.com"))
    record = del_res.scalar_one_or_none()
    assert record is not None
    assert record.email == "expired_del@example.com"


@pytest.mark.asyncio
async def test_purge_all_expired_deleted_accounts_service(db_session):
    """Verify background/admin purge sweep removes all users past 30 days and archives their emails silently."""
    now_utc = datetime.now(timezone.utc)
    user1 = User(
        email="purge1@example.com",
        hashed_password="pw",
        is_active=False,
        deletion_scheduled_at=now_utc - timedelta(days=35),
    )
    user2 = User(
        email="recent_del@example.com",
        hashed_password="pw",
        is_active=False,
        deletion_scheduled_at=now_utc - timedelta(days=10),
    )
    db_session.add_all([user1, user2])
    await db_session.commit()

    purged_count = await purge_all_expired_deleted_accounts(db_session)
    assert purged_count == 1

    # Check purge1 deleted and stored
    p1_res = await db_session.execute(select(DeletedUserEmail).where(DeletedUserEmail.email == "purge1@example.com"))
    assert p1_res.scalar_one_or_none() is not None

    # Check recent_del user still intact
    p2_res = await db_session.execute(select(User).where(User.email == "recent_del@example.com"))
    assert p2_res.scalar_one_or_none() is not None


@pytest.mark.asyncio
async def test_admin_deleted_users_endpoint(client: AsyncClient, db_session):
    """Verify admin endpoint GET /api/v1/admin/deleted-users lists silently stored deleted user emails."""
    admin = User(email="admin_del_test@example.com", hashed_password="pw", is_active=True, is_superuser=True)
    db_session.add(admin)

    deleted_rec = DeletedUserEmail(email="archive_test@example.com")
    db_session.add(deleted_rec)
    await db_session.commit()
    await db_session.refresh(admin)

    token = create_access_token(subject=admin.id)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get("/api/v1/admin/deleted-users", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "items" in data
    assert any(item["email"] == "archive_test@example.com" for item in data["items"])
