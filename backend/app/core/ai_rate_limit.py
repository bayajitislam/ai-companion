"""Short-term sliding-window rate limiter for AI generation requests."""
import asyncio
import logging
import time
from typing import Dict, List, Tuple

logger = logging.getLogger("app.core.ai_rate_limit")


class GenerationRateLimiter:
    """In-memory sliding window rate limiter enforcing short-term request limits."""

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
