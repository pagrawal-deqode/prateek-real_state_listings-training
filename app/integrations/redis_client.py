import redis

from app.core.config import settings

cache_redis = redis.Redis.from_url(
    settings.REDIS_CACHE_URL,
    decode_responses=True
)

rate_limit_redis = redis.Redis.from_url(
    settings.REDIS_RATE_LIMIT_URL,
    decode_responses=True
)