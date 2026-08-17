"""Admin config management routes — GET and PUT /admin/config."""
from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db
from app.models.config import AppConfig
from app.models.user import User
from app.schemas.config import AppConfigResponse, AppConfigUpdate
from app.services.audit_service import log_admin_action
from .shared import SECRET_FIELDS, SECRET_MASK, build_masked_config_response

router = APIRouter()


from app.core.env_helper import ENV_KEY_MAP, update_env_variable

@router.get("/config", response_model=AppConfigResponse)
async def get_app_config(
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Fetch remote configuration with masked secrets for browser protection."""
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db.add(config)
        await db.commit()
        await db.refresh(config)
    return build_masked_config_response(config)


@router.put("/config", response_model=AppConfigResponse)
async def update_app_config(
    body: AppConfigUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
) -> Any:
    """Update configuration settings while protecting secrets and writing env keys directly to .env."""
    result = await db.execute(select(AppConfig).where(AppConfig.id == 1))
    config = result.scalar_one_or_none()
    if not config:
        config = AppConfig(id=1)
        db.add(config)

    update_data = body.model_dump(exclude_unset=True)
    changed_fields = []
    for field, value in update_data.items():
        if value is None:
            continue
        
        # Check if field maps to .env
        if field in ENV_KEY_MAP:
            if value == SECRET_MASK:
                continue
            str_val = str(value) if value is not None else ""
            if update_env_variable(field, str_val):
                changed_fields.append(f"{field} updated in .env")
        else:
            current_val = getattr(config, field, None)
            if current_val != value:
                setattr(config, field, value)
                changed_fields.append(f"{field}: {current_val} -> {value}")

    if changed_fields:
        await db.commit()
        await db.refresh(config)
        await log_admin_action(
            db=db,
            admin_user=admin_user,
            action="update_app_config",
            target_type="config",
            target_id="1",
            details=f"Updated: {', '.join(changed_fields)}",
        )

    return build_masked_config_response(config)

