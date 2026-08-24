"""Per-User and Guest AI Generation Active Concurrency Tracker."""
import asyncio
import logging
from typing import Dict

logger = logging.getLogger("app.core.concurrency")


class GenerationConcurrencyManager:
    """In-memory active generation tracker protecting backend and LLM gateway from simultaneous request storms."""

    _active_counts: Dict[str, int] = {}
    _lock = asyncio.Lock()

    @classmethod
    async def acquire(cls, entity_key: str, max_concurrent: int) -> bool:
        """Attempt to acquire a concurrency slot. Returns True if allowed, False if limit reached."""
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
        async with cls._lock:
            current = cls._active_counts.get(entity_key, 0)
            if current <= 1:
                cls._active_counts.pop(entity_key, None)
            else:
                cls._active_counts[entity_key] = current - 1
