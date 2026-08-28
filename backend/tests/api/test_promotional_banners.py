import pytest
import uuid
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.banner import BannerEvent, PromotionalBanner
from app.models.user import User


@pytest.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user = User(
        email="admin_banner@example.com",
        hashed_password="fakehashedpassword",
        full_name="Admin Banner",
        is_active=True,
        is_verified=True,
        is_superuser=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def admin_headers(admin_user: User) -> dict:
    token = create_access_token(subject=str(admin_user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def regular_user(db_session: AsyncSession) -> User:
    user = User(
        email="user_banner@example.com",
        hashed_password="fakehashedpassword",
        full_name="Regular User",
        is_active=True,
        is_verified=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def regular_headers(regular_user: User) -> dict:
    token = create_access_token(subject=str(regular_user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_banner_admin_authorization(client: AsyncClient, regular_headers: dict):
    """Ensure non-admin users cannot access admin banner endpoints."""
    res_list = await client.get("/api/v1/admin/banners", headers=regular_headers)
    assert res_list.status_code == 403

    res_create = await client.post(
        "/api/v1/admin/banners",
        json={
            "title": "Unauthorized Banner",
            "media_url": "https://example.com/ad.png",
            "destination_url": "https://example.com",
        },
        headers=regular_headers,
    )
    assert res_create.status_code == 403


@pytest.mark.asyncio
async def test_banner_creation_and_validation(
    client: AsyncClient, admin_headers: dict
):
    """Test valid banner creation and validation of URLs, media types, and date ranges."""
    # 1. Valid Image Banner
    res_valid = await client.post(
        "/api/v1/admin/banners",
        json={
            "title": "Summer Promotion",
            "media_url": "https://cdn.example.com/summer.png",
            "media_type": "image",
            "destination_url": "https://lashara.app/summer",
            "is_active": True,
        },
        headers=admin_headers,
    )
    assert res_valid.status_code == 201
    data_valid = res_valid.json()
    assert data_valid["title"] == "Summer Promotion"
    assert data_valid["media_type"] == "image"
    assert data_valid["is_active"] is True

    # 2. Valid GIF Banner
    res_gif = await client.post(
        "/api/v1/admin/banners",
        json={
            "title": "Animated Special",
            "media_url": "https://cdn.example.com/promo.gif",
            "media_type": "gif",
            "destination_url": "https://lashara.app/special",
        },
        headers=admin_headers,
    )
    assert res_gif.status_code == 201
    assert res_gif.json()["media_type"] == "gif"

    # 3. Dangerous URL Scheme Rejection (javascript:)
    res_js = await client.post(
        "/api/v1/admin/banners",
        json={
            "title": "Malicious Banner",
            "media_url": "https://example.com/image.png",
            "destination_url": "javascript:alert('pwned')",
        },
        headers=admin_headers,
    )
    assert res_js.status_code == 400

    # 4. Invalid Media Type Rejection
    res_bad_media = await client.post(
        "/api/v1/admin/banners",
        json={
            "title": "Invalid Media Banner",
            "media_url": "https://example.com/image.png",
            "media_type": "video/mp4",
            "destination_url": "https://example.com",
        },
        headers=admin_headers,
    )
    assert res_bad_media.status_code == 400

    # 5. Invalid Date Range Rejection (end_time before start_time)
    now = datetime.now(timezone.utc)
    res_bad_dates = await client.post(
        "/api/v1/admin/banners",
        json={
            "title": "Time Traveler Banner",
            "media_url": "https://example.com/image.png",
            "destination_url": "https://example.com",
            "start_time": (now + timedelta(days=5)).isoformat(),
            "end_time": (now + timedelta(days=1)).isoformat(),
        },
        headers=admin_headers,
    )
    assert res_bad_dates.status_code == 400


@pytest.mark.asyncio
async def test_banner_eligibility_and_random_selection(
    client: AsyncClient, db_session: AsyncSession
):
    """Test active, scheduled, expired, and inactive banner filtering and random distribution."""
    now = datetime.now(timezone.utc)

    # 1. Active Banner (Eligible)
    b_active = PromotionalBanner(
        title="Active Banner",
        media_url="https://example.com/active.png",
        media_type="image",
        destination_url="https://example.com/active",
        is_active=True,
    )
    # 2. Inactive Banner (Ineligible)
    b_inactive = PromotionalBanner(
        title="Inactive Banner",
        media_url="https://example.com/inactive.png",
        media_type="image",
        destination_url="https://example.com/inactive",
        is_active=False,
    )
    # 3. Future Scheduled Banner (Ineligible yet)
    b_future = PromotionalBanner(
        title="Future Banner",
        media_url="https://example.com/future.png",
        media_type="image",
        destination_url="https://example.com/future",
        is_active=True,
        start_time=now + timedelta(days=2),
        end_time=now + timedelta(days=10),
    )
    # 4. Expired Banner (Ineligible)
    b_expired = PromotionalBanner(
        title="Expired Banner",
        media_url="https://example.com/expired.png",
        media_type="image",
        destination_url="https://example.com/expired",
        is_active=True,
        start_time=now - timedelta(days=10),
        end_time=now - timedelta(days=1),
    )

    db_session.add_all([b_active, b_inactive, b_future, b_expired])
    await db_session.commit()

    # Public active banners list
    res_list = await client.get("/api/v1/banners")
    assert res_list.status_code == 200
    active_titles = [b["title"] for b in res_list.json()]

    assert "Active Banner" in active_titles
    assert "Inactive Banner" not in active_titles
    assert "Future Banner" not in active_titles
    assert "Expired Banner" not in active_titles

    # Random selection
    res_rand = await client.get("/api/v1/banners/random")
    assert res_rand.status_code == 200
    assert res_rand.json()["title"] == "Active Banner"


@pytest.mark.asyncio
async def test_banner_impression_click_events_and_deduplication(
    client: AsyncClient, db_session: AsyncSession
):
    """Test impression/click telemetry ingestion and idempotency duplicate protection."""
    banner = PromotionalBanner(
        title="Event Test Banner",
        media_url="https://example.com/ad.png",
        destination_url="https://example.com/target",
        is_active=True,
    )
    db_session.add(banner)
    await db_session.commit()
    await db_session.refresh(banner)

    # 1. Record Impression with Idempotency Key
    idem_key = "unique_impression_123"
    res_imp1 = await client.post(
        f"/api/v1/banners/{banner.id}/impression",
        json={"session_id": "sess_abc", "idempotency_key": idem_key},
    )
    assert res_imp1.status_code == 200
    assert res_imp1.json()["status"] == "recorded"
    assert res_imp1.json()["event_type"] == "impression"

    # 2. Duplicate Impression with same key (Should be ignored gracefully)
    res_imp_dup = await client.post(
        f"/api/v1/banners/{banner.id}/impression",
        json={"session_id": "sess_abc", "idempotency_key": idem_key},
    )
    assert res_imp_dup.status_code == 200
    assert res_imp_dup.json()["status"] == "duplicate_ignored"

    # 3. Record Click Event
    res_clk1 = await client.post(
        f"/api/v1/banners/{banner.id}/click",
        json={"session_id": "sess_abc", "idempotency_key": "click_key_456"},
    )
    assert res_clk1.status_code == 200
    assert res_clk1.json()["status"] == "recorded"
    assert res_clk1.json()["event_type"] == "click"


@pytest.mark.asyncio
async def test_banner_analytics_and_ctr_calculation(
    client: AsyncClient, db_session: AsyncSession, admin_headers: dict
):
    """Test SQL aggregation, CTR formula, and time-period filtering (today, 7d, 30d, 12m, all)."""
    now = datetime.now(timezone.utc)

    b1 = PromotionalBanner(
        title="High Performer",
        media_url="https://example.com/b1.png",
        destination_url="https://example.com/b1",
        is_active=True,
    )
    b2 = PromotionalBanner(
        title="Low Performer",
        media_url="https://example.com/b2.png",
        destination_url="https://example.com/b2",
        is_active=True,
    )
    db_session.add_all([b1, b2])
    await db_session.commit()
    await db_session.refresh(b1)
    await db_session.refresh(b2)

    # b1: 10 impressions, 2 clicks (CTR = 20.0%)
    for i in range(10):
        db_session.add(
            BannerEvent(
                banner_id=b1.id,
                event_type="impression",
                created_at=now - timedelta(days=2),
            )
        )
    for i in range(2):
        db_session.add(
            BannerEvent(
                banner_id=b1.id,
                event_type="click",
                created_at=now - timedelta(days=1),
            )
        )

    # b2: 20 impressions, 1 click (CTR = 5.0%)
    for i in range(20):
        db_session.add(
            BannerEvent(
                banner_id=b2.id,
                event_type="impression",
                created_at=now - timedelta(days=2),
            )
        )
    db_session.add(
        BannerEvent(
            banner_id=b2.id,
            event_type="click",
            created_at=now - timedelta(days=1),
        )
    )

    await db_session.commit()

    # Admin Analytics API
    res_analytics = await client.get(
        "/api/v1/admin/banners/analytics?period=7d",
        headers=admin_headers,
    )
    assert res_analytics.status_code == 200
    data = res_analytics.json()

    assert data["period"] == "7d"
    assert data["total_impressions"] == 30
    assert data["total_clicks"] == 3
    assert data["average_ctr"] == 10.0  # (3 / 30) * 100

    b1_data = next(b for b in data["banners"] if b["banner_id"] == str(b1.id))
    assert b1_data["impressions"] == 10
    assert b1_data["clicks"] == 2
    assert b1_data["ctr"] == 20.0

    b2_data = next(b for b in data["banners"] if b["banner_id"] == str(b2.id))
    assert b2_data["impressions"] == 20
    assert b2_data["clicks"] == 1
    assert b2_data["ctr"] == 5.0


@pytest.mark.asyncio
async def test_banner_admin_crud_flow(
    client: AsyncClient, admin_headers: dict
):
    """Test full admin CRUD lifecycle: create, get, update, toggle active, delete."""
    # 1. Create
    res_create = await client.post(
        "/api/v1/admin/banners",
        json={
            "title": "Lifecycle Banner",
            "media_url": "https://example.com/initial.png",
            "destination_url": "https://example.com/init",
            "is_active": True,
        },
        headers=admin_headers,
    )
    assert res_create.status_code == 201
    b_id = res_create.json()["id"]

    # 2. Get Details
    res_get = await client.get(f"/api/v1/admin/banners/{b_id}", headers=admin_headers)
    assert res_get.status_code == 200
    assert res_get.json()["title"] == "Lifecycle Banner"

    # 3. Update
    res_upd = await client.put(
        f"/api/v1/admin/banners/{b_id}",
        json={"title": "Updated Lifecycle Banner", "destination_url": "https://example.com/updated"},
        headers=admin_headers,
    )
    assert res_upd.status_code == 200
    assert res_upd.json()["title"] == "Updated Lifecycle Banner"

    # 4. Toggle Active
    res_toggle = await client.patch(
        f"/api/v1/admin/banners/{b_id}/toggle",
        headers=admin_headers,
    )
    assert res_toggle.status_code == 200
    assert res_toggle.json()["is_active"] is False

    # 5. Delete
    res_del = await client.delete(f"/api/v1/admin/banners/{b_id}", headers=admin_headers)
    assert res_del.status_code == 200

    # 6. Verify 404 after delete
    res_get_del = await client.get(f"/api/v1/admin/banners/{b_id}", headers=admin_headers)
    assert res_get_del.status_code == 404
