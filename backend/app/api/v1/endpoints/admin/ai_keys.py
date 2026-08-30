"""Admin AI Key and Custom Model configuration management routes."""
from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db, invalidate_system_config_cache
from app.core.security import encrypt_secret
from app.models.ai_key import AIKeyConfig
from app.models.config import AppConfig
from app.models.user import User
from app.schemas.ai_key import (
    AIKeyConfigCreate,
    AIKeyConfigResponse,
    AIKeyConfigUpdate,
)
from app.services.audit_service import log_admin_action

router = APIRouter()


async def _get_app_config_or_create(db: AsyncSession) -> AppConfig:
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db.add(config)
        await db.commit()
        await db.refresh(config)
    return config


def _build_response_item(key_cfg: AIKeyConfig, app_config: AppConfig) -> AIKeyConfigResponse:
    return AIKeyConfigResponse(
        id=key_cfg.id,
        name=key_cfg.name,
        provider=key_cfg.provider,
        model_name=key_cfg.model_name,
        api_key_masked=key_cfg.api_key_masked,
        is_active=key_cfg.is_active,
        input_price_per_1m=key_cfg.input_price_per_1m,
        output_price_per_1m=key_cfg.output_price_per_1m,
        is_free_tier=bool(app_config.free_ai_key_id == key_cfg.id),
        is_vip_tier=bool(app_config.vip_ai_key_id == key_cfg.id),
        created_at=key_cfg.created_at,
        updated_at=key_cfg.updated_at,
    )


@router.get("/ai-keys", response_model=List[AIKeyConfigResponse])
async def list_ai_keys(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """List all registered AI Provider API Keys and custom model configs with masked secrets."""
    app_config = await _get_app_config_or_create(db)
    result = await db.execute(select(AIKeyConfig).order_by(AIKeyConfig.created_at.desc()))
    keys = result.scalars().all()
    return [_build_response_item(k, app_config) for k in keys]


@router.post("/ai-keys", response_model=AIKeyConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_ai_key(
    body: AIKeyConfigCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Register a new AI API Key and model config. Stored encrypted at rest using AES-256."""
    encrypted = encrypt_secret(body.api_key)
    if not encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="API Key cannot be empty.",
        )

    key_cfg = AIKeyConfig(
        name=body.name.strip(),
        provider=body.provider.strip().lower(),
        model_name=body.model_name.strip(),
        encrypted_api_key=encrypted,
        is_active=body.is_active,
        input_price_per_1m=body.input_price_per_1m,
        output_price_per_1m=body.output_price_per_1m,
    )
    db.add(key_cfg)
    await db.commit()
    await db.refresh(key_cfg)

    invalidate_system_config_cache()
    app_config = await _get_app_config_or_create(db)

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="create_ai_key",
        target_type="ai_key",
        target_id=str(key_cfg.id),
        details=f"Added AI key '{key_cfg.name}' for provider '{key_cfg.provider}' with model '{key_cfg.model_name}'",
    )

    return _build_response_item(key_cfg, app_config)


@router.patch("/ai-keys/{key_id}", response_model=AIKeyConfigResponse)
async def update_ai_key(
    key_id: int,
    body: AIKeyConfigUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Update label, provider, model name, active status, pricing, or replace API key with re-encryption."""
    result = await db.execute(select(AIKeyConfig).where(AIKeyConfig.id == key_id))
    key_cfg = result.scalar_one_or_none()
    if not key_cfg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"AI Key configuration with id {key_id} not found.",
        )

    changed = []
    if body.name is not None and body.name.strip() and key_cfg.name != body.name.strip():
        changed.append(f"name: {key_cfg.name} -> {body.name.strip()}")
        key_cfg.name = body.name.strip()

    if body.provider is not None and body.provider.strip() and key_cfg.provider != body.provider.strip().lower():
        changed.append(f"provider: {key_cfg.provider} -> {body.provider.strip().lower()}")
        key_cfg.provider = body.provider.strip().lower()

    if body.model_name is not None and body.model_name.strip() and key_cfg.model_name != body.model_name.strip():
        changed.append(f"model_name: {key_cfg.model_name} -> {body.model_name.strip()}")
        key_cfg.model_name = body.model_name.strip()

    if body.is_active is not None and key_cfg.is_active != body.is_active:
        changed.append(f"is_active: {key_cfg.is_active} -> {body.is_active}")
        key_cfg.is_active = body.is_active

    if body.input_price_per_1m is not None:
        changed.append(f"input_price_per_1m: {key_cfg.input_price_per_1m} -> {body.input_price_per_1m}")
        key_cfg.input_price_per_1m = body.input_price_per_1m

    if body.output_price_per_1m is not None:
        changed.append(f"output_price_per_1m: {key_cfg.output_price_per_1m} -> {body.output_price_per_1m}")
        key_cfg.output_price_per_1m = body.output_price_per_1m

    if body.api_key is not None and body.api_key.strip():
        new_encrypted = encrypt_secret(body.api_key.strip())
        if new_encrypted:
            key_cfg.encrypted_api_key = new_encrypted
            changed.append("api_key: [UPDATED_AND_RE_ENCRYPTED]")

    if changed:
        await db.commit()
        await db.refresh(key_cfg)
        invalidate_system_config_cache()
        await log_admin_action(
            db=db,
            admin_user=admin_user,
            action="update_ai_key",
            target_type="ai_key",
            target_id=str(key_cfg.id),
            details=f"Updated AI key '{key_cfg.name}': {', '.join(changed)}",
        )

    app_config = await _get_app_config_or_create(db)
    return _build_response_item(key_cfg, app_config)


@router.delete("/ai-keys/{key_id}")
async def delete_ai_key(
    key_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Delete an AI API key configuration. Automatically unbinds from free/vip tier if assigned."""
    result = await db.execute(select(AIKeyConfig).where(AIKeyConfig.id == key_id))
    key_cfg = result.scalar_one_or_none()
    if not key_cfg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"AI Key configuration with id {key_id} not found.",
        )

    # Unbind from app_config if currently assigned to any tier
    app_config = await _get_app_config_or_create(db)
    config_updated = False
    if app_config.free_ai_key_id == key_id:
        app_config.free_ai_key_id = None
        config_updated = True
    if app_config.vip_ai_key_id == key_id:
        app_config.vip_ai_key_id = None
        config_updated = True

    key_name = key_cfg.name
    await db.delete(key_cfg)
    if config_updated:
        db.add(app_config)

    await db.commit()
    invalidate_system_config_cache()

    await log_admin_action(
        db=db,
        admin_user=admin_user,
        action="delete_ai_key",
        target_type="ai_key",
        target_id=str(key_id),
        details=f"Deleted AI key '{key_name}' (ID: {key_id})",
    )

    return {"detail": f"AI Key configuration '{key_name}' deleted successfully."}
