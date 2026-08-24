import pytest
from httpx import AsyncClient
from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_fcm_device_token_registration_and_admin_campaign(client: AsyncClient, db_session):
    """Verify FCM token registration, admin test push, broadcast campaign, and click telemetry."""
    # 1. Create Normal User
    user = User(
        email="fcm_user@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
    )
    # 2. Create Admin User
    admin = User(
        email="fcm_admin@example.com",
        hashed_password="pw",
        is_active=True,
        is_superuser=True,
    )
    db_session.add(user)
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(user)
    await db_session.refresh(admin)

    user_token = create_access_token(subject=user.id)
    admin_token = create_access_token(subject=admin.id)

    # 3. Register FCM Device Token for Normal User
    res = await client.post(
        "/api/v1/me/device-token",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"fcm_token": "sample_device_fcm_token_12345", "push_enabled": True},
    )
    assert res.status_code == 200

    # 4. Admin Send Test Push Notification
    res = await client.post(
        "/api/v1/admin/notifications/send-test",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "fcm_user@example.com",
            "title": "Test Alert",
            "body": "Hello World",
            "target_screen": "/chats",
        },
    )
    assert res.status_code == 200
    assert res.json()["status"] in ("success", "simulated")

    # 5. Admin Broadcast Notification Campaign
    res = await client.post(
        "/api/v1/admin/notifications/broadcast",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "title": "Daily Bonus ⚡",
            "body": "Your energy has reset!",
            "target_screen": "/premium",
        },
    )
    assert res.status_code == 201
    campaign_data = res.json()
    campaign_id = campaign_data["id"]
    assert campaign_data["sent_count"] >= 1

    # 6. User Click Telemetry
    res = await client.post(f"/api/v1/notifications/{campaign_id}/click")
    assert res.status_code == 200

    # 7. Admin Analytics View
    res = await client.get(
        "/api/v1/admin/notifications/analytics",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    analytics = res.json()
    assert analytics["total_campaigns"] >= 1
    assert analytics["total_clicks"] >= 1

    # 8. User Logout Token Removal
    res = await client.delete(
        "/api/v1/me/device-token",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res.status_code == 200
    await db_session.refresh(user)
    assert user.fcm_token is None

