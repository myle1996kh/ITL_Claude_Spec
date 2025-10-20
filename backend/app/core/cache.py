"""Redis cache client with tenant namespacing"""
import json
from typing import Any, Optional
import redis.asyncio as aioredis
from app.core.config import settings

# Global redis client instance
_redis_client: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    """Get or create Redis client instance"""
    global _redis_client
    if _redis_client is None:
        _redis_client = await aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            max_connections=50,
        )
    return _redis_client


async def close_redis():
    """Close Redis connection"""
    global _redis_client
    if _redis_client:
        await _redis_client.close()
        _redis_client = None


def get_tenant_key(tenant_id: str, key: str) -> str:
    """
    Generate tenant-namespaced cache key.

    Args:
        tenant_id: Tenant UUID
        key: Cache key (e.g., "agent:123", "conversation:456")

    Returns:
        Namespaced key like "tenant:uuid:agent:123"
    """
    return f"tenant:{tenant_id}:{key}"


async def get_cached(tenant_id: str, key: str) -> Optional[Any]:
    """
    Get value from cache with tenant namespacing.

    Args:
        tenant_id: Tenant UUID
        key: Cache key

    Returns:
        Cached value (deserialized from JSON) or None if not found
    """
    redis = await get_redis()
    cache_key = get_tenant_key(tenant_id, key)
    cached_value = await redis.get(cache_key)

    if cached_value:
        try:
            return json.loads(cached_value)
        except json.JSONDecodeError:
            return cached_value

    return None


async def set_cached(
    tenant_id: str, key: str, value: Any, ttl: int = 3600
) -> bool:
    """
    Set value in cache with tenant namespacing.

    Args:
        tenant_id: Tenant UUID
        key: Cache key
        value: Value to cache (will be JSON serialized)
        ttl: Time to live in seconds (default: 1 hour)

    Returns:
        True if successful
    """
    redis = await get_redis()
    cache_key = get_tenant_key(tenant_id, key)

    try:
        serialized_value = json.dumps(value) if not isinstance(value, str) else value
        await redis.setex(cache_key, ttl, serialized_value)
        return True
    except Exception:
        return False


async def delete_cached(tenant_id: str, key: str) -> bool:
    """
    Delete value from cache with tenant namespacing.

    Args:
        tenant_id: Tenant UUID
        key: Cache key

    Returns:
        True if key was deleted
    """
    redis = await get_redis()
    cache_key = get_tenant_key(tenant_id, key)
    result = await redis.delete(cache_key)
    return result > 0


async def increment_counter(
    tenant_id: str, key: str, amount: int = 1, ttl: Optional[int] = None
) -> int:
    """
    Increment counter in cache (for rate limiting).

    Args:
        tenant_id: Tenant UUID
        key: Counter key
        amount: Increment amount (default: 1)
        ttl: Time to live in seconds (optional)

    Returns:
        New counter value
    """
    redis = await get_redis()
    cache_key = get_tenant_key(tenant_id, key)

    count = await redis.incrby(cache_key, amount)

    if ttl and count == amount:  # First increment, set TTL
        await redis.expire(cache_key, ttl)

    return count
