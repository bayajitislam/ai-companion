"""Per-User and Guest AI Generation Active Concurrency Tracker with optional Redis support."""
import asyncio
import logging
from typing import Any, Dict, Optional

from app.core.config import settings

logger = logging.getLogger("app.core.concurrency")

_redis_client: Optional[Any] = None


async def _get_redis_client() -> Optional[Any]:
    global _redis_client
    if not settings.REDIS_URL:
        return None
    if _redis_client is not None:
        return _redis_client
    try:
        import redis.asyncio as aioredis
        _redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        return _redis_client
    except Exception as e:
        logger.warning(f"Could not connect to Redis at {settings.REDIS_URL}: {e}. Falling back to in-memory.")
        return None


class GenerationConcurrencyManager:
    """Active generation tracker protecting backend and LLM gateway from simultaneous request storms.
    
    Operates in distributed mode via Redis when REDIS_URL is configured, or in-memory when standalone.
    """

    _active_counts: Dict[str, int] = {}
    _lock = asyncio.Lock()

    @classmethod
    async def acquire(cls, entity_key: str, max_concurrent: int) -> bool:
        """Attempt to acquire a concurrency slot. Returns True if allowed, False if limit reached."""
        r = await _get_redis_client()
        if r:
            try:
                redis_key = f"concurrency:{entity_key}"
                current = await r.incr(redis_key)
                if current == 1:
                    await r.expire(redis_key, 120)  # Safety TTL 2 minutes
                if current > max_concurrent:
                    await r.decr(redis_key)
                    logger.warning(f"Redis Concurrency limit reached for {entity_key}: {current - 1}/{max_concurrent}")
                    return False
                return True
            except Exception as e:
                logger.warning(f"Redis concurrency acquire failed ({e}). Falling back to in-memory.")

        async with cls._lock:
            current = cls._active_counts.get(entity_key, 0)
            if current >= max_concurrent:
                logger.warning(f"Concurrency limit reached for {entity_key}: {current}/{max_concurrent}")
                return False
            cls._active_counts[entity_key] = current + 1
            return True

    @classmethod
    async def release(cls, entity_key: str) -> None:
        """Release an active concurrency slot in a guaranteed finally block."""
        r = await _get_redis_client()
        if r:
            try:
                redis_key = f"concurrency:{entity_key}"
                val = await r.decr(redis_key)
                if val <= 0:
                    await r.delete(redis_key)
                return
            except Exception as e:
                logger.warning(f"Redis concurrency release failed ({e}). Releasing in-memory.")

        async with cls._lock:
            current = cls._active_counts.get(entity_key, 0)
            if current <= 1:
                cls._active_counts.pop(entity_key, None)
            else:
                cls._active_counts[entity_key] = current - 1

