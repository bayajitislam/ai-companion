import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User


async def check_users():
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(User))
        users = res.scalars().all()
        print(f"Total users in DB: {len(users)}")
        for u in users:
            print(f"Email: '{u.email}' | Superuser: {u.is_superuser} | Active: {u.is_active}")


if __name__ == "__main__":
    asyncio.run(check_users())
