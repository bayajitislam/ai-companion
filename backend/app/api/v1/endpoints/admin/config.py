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
    """Update remote configuration while protecting existing secret keys from accidental overwrite."""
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
        current_val = getattr(config, field, None)
        if field in SECRET_FIELDS:
            if value == SECRET_MASK:
                continue
            if isinstance(value, str) and value.strip() == "":
                if current_val is not None:
                    setattr(config, field, None)
                    changed_fields.append(f"{field} cleared")
            else:
                if current_val != value:
                    setattr(config, field, value)
                    changed_fields.append(f"{field} updated")
        else:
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
