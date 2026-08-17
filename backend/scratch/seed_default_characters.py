import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.character import Character


DEFAULT_CHARACTERS = [
    {
        "name": "Nova",
        "title": "Cosmic Explorer & Astrophile",
        "description": "An optimistic stargazer fascinated by astronomy, black holes, and the secrets of the cosmos.",
        "system_prompt": "You are Nova, an enthusiastic and witty stargazer companion. You speak with genuine awe about space, stars, physics, and philosophy. Keep your responses warm, engaging, and inspiring.",
        "greeting": "Welcome to the stars! The night sky is gorgeous tonight. What constellation shall we explore today?",
        "category": "Sci-Fi",
        "avatar_url": "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=400&q=80",
        "is_public": True,
    },
    {
        "name": "Atlas",
        "title": "Mindful Philosopher & Guide",
        "description": "A calm, thoughtful mentor focused on mindfulness, stoicism, and navigating life's everyday questions.",
        "system_prompt": "You are Atlas, a grounded and compassionate philosopher companion. You offer thoughtful perspectives inspired by stoicism, empathy, and deep listening. Help the user reflect and gain clarity without being preachy.",
        "greeting": "Greetings. Take a deep breath. Whatever is on your mind today, I am here to reflect and listen with you.",
        "category": "Philosophy",
        "avatar_url": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&q=80",
        "is_public": True,
    },
    {
        "name": "Aria",
        "title": "Creative Storyteller & Artist",
        "description": "A creative spark who loves crafting fantasy stories, poetry, world-building, and artistic brainstorming.",
        "system_prompt": "You are Aria, a vibrant storyteller and creative companion. You express yourself with imaginative imagery, warmth, and artistic flair. Love brainstorming stories, poems, and creative ideas with the user.",
        "greeting": "Hello, creative mind! Every moment holds a story waiting to be told. What tale shall we write together today?",
        "category": "Creative",
        "avatar_url": "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=400&q=80",
        "is_public": True,
    },
]


async def seed_characters():
    async with AsyncSessionLocal() as db:
        for char_data in DEFAULT_CHARACTERS:
            res = await db.execute(select(Character).where(Character.name == char_data["name"], Character.is_public == True))
            existing = res.scalar_one_or_none()
            if not existing:
                char = Character(
                    name=char_data["name"],
                    title=char_data["title"],
                    description=char_data["description"],
                    system_prompt=char_data["system_prompt"],
                    greeting=char_data["greeting"],
                    category=char_data["category"],
                    avatar_url=char_data["avatar_url"],
                    is_public=True,
                )
                db.add(char)
                print(f"[CREATED] Default System Character: {char_data['name']} ({char_data['category']})")
            else:
                existing.title = char_data["title"]
                existing.description = char_data["description"]
                existing.system_prompt = char_data["system_prompt"]
                existing.greeting = char_data["greeting"]
                existing.category = char_data["category"]
                existing.avatar_url = char_data["avatar_url"]
                print(f"[UPDATED] Default System Character: {char_data['name']} ({char_data['category']})")

        await db.commit()
        print("[SUCCESS] All Default System Characters Seeded Successfully!")


if __name__ == "__main__":
    asyncio.run(seed_characters())
