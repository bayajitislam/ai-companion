import asyncio
import logging
from sqlalchemy import select
from app.core.config import settings
from app.core.security import get_password_hash
from app.db.session import AsyncSessionLocal
from app.models.config import AppConfig
from app.models.user import User

logger = logging.getLogger("app.db.init_db")


async def init_db() -> None:
    async with AsyncSessionLocal() as db:
        # 1. Create/Update Initial Superuser from environment settings
        admin_email = settings.FIRST_SUPERUSER_EMAIL.strip().lower()
        admin_password = settings.FIRST_SUPERUSER_PASSWORD

        result = await db.execute(select(User).where(User.email == admin_email))
        user = result.scalar_one_or_none()

        if not user:
            print(f"[INIT DB] Creating Initial Superuser: {admin_email}")
            user = User(
                email=admin_email,
                hashed_password=get_password_hash(admin_password),
                full_name="Admin System Owner",
                is_active=True,
                is_superuser=True,
                is_verified=True,
            )
            db.add(user)
            await db.commit()
            print(f"[SUCCESS] Superuser Created: {admin_email}")
        else:
            user.hashed_password = get_password_hash(admin_password)
            user.is_superuser = True
            user.is_verified = True
            user.is_active = True
            await db.commit()
            print(f"[SUCCESS] Superuser Credentials Updated: {admin_email}")

        # 2. Ensure AppConfig default row exists
        config_res = await db.execute(select(AppConfig).where(AppConfig.id == 1))
        config = config_res.scalar_one_or_none()
        if not config:
            config = AppConfig(id=1)
            db.add(config)
            await db.commit()
            print("[SUCCESS] Default AppConfig row initialized.")


if __name__ == "__main__":
    asyncio.run(init_db())
