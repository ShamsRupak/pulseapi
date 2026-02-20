import json
from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

redis_client: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global redis_client
    if redis_client is None:
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return redis_client


async def close_redis() -> None:
    global redis_client
    if redis_client is not None:
        await redis_client.close()
        redis_client = None


async def cache_get(key: str) -> Any | None:
    """Get a cached value by key."""
    r = await get_redis()
    try:
        value = await r.get(key)
        if value is not None:
            return json.loads(value)
    except Exception:
        logger.warning(f"Redis cache get failed for key: {key}")
    return None


async def cache_set(key: str, value: Any, ttl_seconds: int = 60) -> None:
    """Set a cached value with TTL."""
    r = await get_redis()
    try:
        await r.set(key, json.dumps(value, default=str), ex=ttl_seconds)
    except Exception:
        logger.warning(f"Redis cache set failed for key: {key}")


async def cache_delete_pattern(pattern: str) -> None:
    """Delete all keys matching a pattern."""
    r = await get_redis()
    try:
        cursor = 0
        while True:
            cursor, keys = await r.scan(cursor=cursor, match=pattern, count=100)
            if keys:
                await r.delete(*keys)
            if cursor == 0:
                break
    except Exception:
        logger.warning(f"Redis cache delete pattern failed for: {pattern}")


async def check_rate_limit(key: str, max_requests: int, window_seconds: int = 60) -> bool:
    """
    Fixed-window rate limiter. Returns True if the request is allowed, False if rate limited.
    """
    r = await get_redis()
    try:
        current = await r.incr(key)
        if current == 1:
            await r.expire(key, window_seconds)
        return current <= max_requests
    except Exception:
        logger.warning(f"Redis rate limit check failed for key: {key}")
        return True  # Fail open
