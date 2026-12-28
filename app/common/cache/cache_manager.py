import json
import logging

from redis.exceptions import RedisError

from app.integrations.redis_client import cache_redis
from app.core.config import settings

logger = logging.getLogger(__name__)

def get_cache(key: str):
    try:
        cached_data = cache_redis.get(key)

        if cached_data is None:
            return None

        return json.loads(cached_data)

    except (RedisError, json.JSONDecodeError):
        logger.exception("Redis cache read failed for key: %s", key)
        return None


def set_cache(
    key: str,
    data,
    ttl: int | None = None
):
    try:
        cache_redis.setex(
            key,
            ttl or settings.USER_DATA_CACHE_TTL,
            json.dumps(data)
        )

    except (RedisError, TypeError):
        logger.exception("Redis cache write failed for key: %s", key)


def delete_cache(key: str):
    try:
        cache_redis.delete(key)

    except RedisError:
        logger.exception("Redis cache deletion failed for key: %s", key)


def delete_cache_pattern(pattern: str):
    """
    Delete every cache key matching a pattern.

    SCAN is used instead of KEYS so Redis does not have to
    block while scanning a large keyspace.
    """

    try:
        keys = list(cache_redis.scan_iter(match=pattern))

        if keys:
            cache_redis.delete(*keys)

    except RedisError:
        logger.exception(
            "Redis cache pattern deletion failed: %s",
            pattern
        )


def invalidate_current_user_cache(user_id: int):
    delete_cache(f"cache:current-user:{user_id}")


def invalidate_favorites_cache(user_id: int):
    delete_cache_pattern(
        f"cache:favorites:user:{user_id}:*"
    )


def invalidate_received_inquiries_cache(user_id: int):
    delete_cache_pattern(
        f"cache:received-inquiries:user:{user_id}:*"
    )


def invalidate_sent_inquiries_cache(user_id: int):
    delete_cache_pattern(
        f"cache:sent-inquiries:user:{user_id}:*"
    )


def invalidate_inquiry_caches(
    owner_id: int,
    sender_id: int
):
    invalidate_received_inquiries_cache(owner_id)
    invalidate_sent_inquiries_cache(sender_id)


def invalidate_my_properties_cache(user_id: int):
    delete_cache_pattern(
        f"cache:my-properties:user:{user_id}:*"
    )