import asyncio
from sqlalchemy import select
from app.core.config import settings
from app.core.security import get_password_hash
from app.db.session import AsyncSessionLocal
from app.models.user import User


async def sync_superusers():
    async with AsyncSessionLocal() as db:
        env_email = settings.FIRST_SUPERUSER_EMAIL.strip().lower()
        env_password = settings.FIRST_SUPERUSER_PASSWORD

        for email, pwd in [
            (env_email, env_password),
            ("admin@bayajitislam.com", "AdminPassword123!"),
            ("bayajit@gmail.com", "779397704!"),
        ]:
            res = await db.execute(select(User).where(User.email == email))
            u = res.scalar_one_or_none()
            if not u:
                u = User(
                    email=email,
                    hashed_password=get_password_hash(pwd),
                    full_name="Admin Owner",
                    is_active=True,
                    is_superuser=True,
                    is_verified=True,
                )
                db.add(u)
            else:
                u.hashed_password = get_password_hash(pwd)
                u.is_superuser = True
                u.is_verified = True
                u.is_active = True
        await db.commit()
        print("[SUCCESS] Superusers synced successfully!")


if __name__ == "__main__":
    asyncio.run(sync_superusers())
