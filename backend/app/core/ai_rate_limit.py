"""Short-term sliding-window rate limiter for AI generation requests with optional Redis support."""
import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings

logger = logging.getLogger("app.core.ai_rate_limit")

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


class GenerationRateLimiter:
    """Sliding window rate limiter enforcing short-term request limits.
    
    Operates in distributed mode via Redis when REDIS_URL is configured, or in-memory when standalone.
    """

    _history: Dict[str, List[float]] = {}
    _lock = asyncio.Lock()

    @classmethod
    async def check_and_record(
        cls, entity_key: str, max_attempts: int, window_seconds: int = 60
    ) -> Tuple[bool, int]:
        """Check if request is within rate limits.
        
        Returns (allowed, retry_after_seconds).
        """
        now = time.time()

        r = await _get_redis_client()
        if r:
            try:
                redis_key = f"ratelimit:ai:{entity_key}"
                clear_before = now - window_seconds
                pipeline = r.pipeline(transaction=True)
                pipeline.zremrangebyscore(redis_key, 0, clear_before)
                pipeline.zcard(redis_key)
                pipeline.zrange(redis_key, 0, 0, withscores=True)
                results = await pipeline.execute()

                current_count = results[1]
                oldest_entries = results[2]

                if current_count >= max_attempts:
                    oldest_ts = oldest_entries[0][1] if oldest_entries else now
                    retry_after = max(1, int(window_seconds - (now - oldest_ts)))
                    logger.warning(f"Redis Rate limit exceeded for {entity_key}: {current_count}/{max_attempts} attempts. Retry after {retry_after}s.")
                    return False, retry_after

                pipeline = r.pipeline(transaction=True)
                pipeline.zadd(redis_key, {str(now): now})
                pipeline.expire(redis_key, window_seconds + 10)
                await pipeline.execute()
                return True, 0
            except Exception as e:
                logger.warning(f"Redis rate limit check failed ({e}). Falling back to in-memory.")

        async with cls._lock:
            timestamps = cls._history.get(entity_key, [])
            valid_timestamps = [t for t in timestamps if now - t < window_seconds]

            if len(valid_timestamps) >= max_attempts:
                oldest = valid_timestamps[0]
                retry_after = max(1, int(window_seconds - (now - oldest)))
                cls._history[entity_key] = valid_timestamps
                logger.warning(f"Rate limit exceeded for {entity_key}: {len(valid_timestamps)}/{max_attempts} attempts. Retry after {retry_after}s.")
                return False, retry_after

            valid_timestamps.append(now)
            cls._history[entity_key] = valid_timestamps
            return True, 0

