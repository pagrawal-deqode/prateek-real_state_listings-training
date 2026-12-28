from fastapi import HTTPException, Request, status
from redis.exceptions import RedisError

from app.core.config import settings
from app.integrations.redis_client import rate_limit_redis


LOGIN_RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])

if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

local ttl = redis.call("TTL", KEYS[1])

return {current, ttl}
"""


def enforce_login_rate_limit(request: Request):
    client_ip = (
        request.client.host
        if request.client
        else "unknown"
    )

    redis_key = f"login-rate-limit:{client_ip}"

    try:
        result = rate_limit_redis.eval(
            LOGIN_RATE_LIMIT_SCRIPT,
            1,
            redis_key,
            settings.LOGIN_RATE_LIMIT_WINDOW
        )

        request_count = int(result[0])
        remaining_seconds = int(result[1])

    except RedisError:
        # Fail closed: do not allow unlimited login attempts
        # when the rate limiter is unavailable.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Login service is temporarily unavailable"
        )

    if request_count > settings.LOGIN_RATE_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
            headers={
                "Retry-After": str(max(remaining_seconds, 1))
            }
        )