import pytest
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.base import Base
from app.db.session import get_db

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(autouse=True)
async def setup_db(monkeypatch):
    # Disable rate limiting during test execution
    from app.core.rate_limit import limiter
    limiter.enabled = False
    if hasattr(app.state, "limiter"):
        app.state.limiter.enabled = False

    # Reset GOOGLE_PLAY_RTDN_TOKEN to None and ENVIRONMENT to testing during unit testing
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_TOKEN", None)
    monkeypatch.setattr(settings, "GOOGLE_PLAY_RTDN_AUDIENCE", None)
    monkeypatch.setattr(settings, "ENVIRONMENT", "testing")

    async def mock_send_otp_email(*args, **kwargs):
        return True

    monkeypatch.setattr("app.services.email.send_otp_email", mock_send_otp_email)
    monkeypatch.setattr("app.api.v1.endpoints.auth.send_otp_email", mock_send_otp_email)

    # Reset in-memory config cache for test isolation
    from app.api.deps import invalidate_system_config_cache
    invalidate_system_config_cache()

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    invalidate_system_config_cache()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        yield session


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
