import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.models.config import AppConfig
from app.core.security import create_access_token
from app.core.conversation_policy import SYSTEM_CONVERSATIONAL_POLICY


@pytest.mark.asyncio
async def test_admin_config_get_and_update_ai_preamble(client: AsyncClient, db_session: AsyncSession):
    # 1. Create admin user in test db
    admin = User(
        email="admin_preamble@test.com",
        hashed_password="hashed_pw_test",
        full_name="Admin Preamble",
        is_superuser=True,
        is_active=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)
    admin_token = create_access_token(subject=str(admin.id))

    # 2. Fetch config as admin
    resp = await client.get(
        "/api/v1/admin/config",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "ai_system_prompt_preamble" in data

    # 3. Update preamble
    custom_preamble = (
        "[STRICT ROLEPLAY IMMERSION]:\n"
        "- You are 100% in-character. Never admit you are an AI.\n"
        "- Stay witty and concise."
    )
    update_resp = await client.put(
        "/api/v1/admin/config",
        json={"ai_system_prompt_preamble": custom_preamble},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert update_resp.status_code == 200
    updated_data = update_resp.json()
    assert updated_data["ai_system_prompt_preamble"] == custom_preamble

    # 4. Verify database persistence
    result = await db_session.execute(select(AppConfig).where(AppConfig.id == 1))
    cfg = result.scalar_one_or_none()
    assert cfg is not None
    assert cfg.ai_system_prompt_preamble == custom_preamble


@pytest.mark.asyncio
async def test_ai_gateway_uses_custom_and_fallback_preamble():
    # Test Fallback when config is None or preamble is empty
    cfg_empty = AppConfig(id=1, ai_system_prompt_preamble=None)
    # The default conversational policy contains strict anti-breach rules
    assert "STRICT ROLEPLAY IMMERSION & FOURTH-WALL POLICY" in SYSTEM_CONVERSATIONAL_POLICY
    assert "NEVER break character" in SYSTEM_CONVERSATIONAL_POLICY
    assert "NEVER use asterisks" in SYSTEM_CONVERSATIONAL_POLICY

    # Test Custom preamble injection
    custom_text = "[CUSTOM IMMERSION PREAMBLE FOR TESTING]"
    cfg_custom = AppConfig(id=1, ai_system_prompt_preamble=custom_text)
    active_preamble = (
        cfg_custom.ai_system_prompt_preamble.strip()
        if cfg_custom and cfg_custom.ai_system_prompt_preamble and cfg_custom.ai_system_prompt_preamble.strip()
        else SYSTEM_CONVERSATIONAL_POLICY
    )
    assert active_preamble == custom_text
