import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_upload_avatar_valid_png(client: AsyncClient, db_session: AsyncSession):
    """Verify upload avatar accepts valid PNG header."""
    user = User(
        email="avatar_uploader@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)

    # Valid PNG binary header
    valid_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4"

    response = await client.post(
        "/api/v1/uploads/avatar",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("avatar.png", valid_png, "image/png")},
    )

    assert response.status_code == 200
    data = response.json()
    assert "avatar_url" in data
    assert data["avatar_url"].startswith("http") or data["avatar_url"].startswith("/uploads/")


@pytest.mark.asyncio
async def test_upload_avatar_fake_png_rejected(client: AsyncClient, db_session: AsyncSession):
    """Verify upload avatar rejects forged image with text/script content."""
    user = User(
        email="fake_avatar@example.com",
        hashed_password="pw",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token(subject=user.id)

    # Malicious text script disguised as image/png
    fake_png = b"console.log('malicious script pretending to be png');"

    response = await client.post(
        "/api/v1/uploads/avatar",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("avatar.png", fake_png, "image/png")},
    )

    assert response.status_code == 400
    assert response.json()["detail"].startswith("Invalid image payload")
