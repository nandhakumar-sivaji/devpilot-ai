"""Fixed-window rate limiting in Redis, with an in-process fallback when Redis is down."""

import hashlib
import logging
import time

from redis.exceptions import RedisError

from app.core.errors import TooManyRequests
from app.core.redis import PREFIX, get_redis

logger = logging.getLogger("devpilot.rate_limit")
_local: dict[str, tuple[int, float]] = {}

_SCRIPT = """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return {n, redis.call('TTL', KEYS[1])}
"""


def _count_locally(key: str, window: int) -> tuple[int, int]:
    now = time.monotonic()
    if len(_local) > 10_000:
        for stale in [k for k, (_, end) in _local.items() if end <= now]:
            del _local[stale]
    count, end = _local.get(key, (0, now + window))
    if end <= now:
        count, end = 0, now + window
    _local[key] = (count + 1, end)
    return count + 1, max(1, int(end - now))


def _key(scope: str, identity: str) -> str:
    # Hashed so that email addresses are not stored in Redis.
    return f"{PREFIX}rl:{scope}:{hashlib.sha256(identity.encode()).hexdigest()[:32]}"


async def enforce(scope: str, identity: str, *, limit: int, window: int) -> None:
    key = _key(scope, identity)
    try:
        count, ttl = await get_redis().eval(_SCRIPT, 1, key, str(window))  # type: ignore[misc]
    except RedisError:
        logger.warning("Redis is unavailable; counting requests in this process instead")
        count, ttl = _count_locally(key, window)
    if int(count) > limit:
        retry = max(1, int(ttl))
        wait = "a minute" if retry <= 60 else f"{-(-retry // 60)} minutes"
        raise TooManyRequests(
            f"Too many attempts. Try again in {wait}.", headers={"Retry-After": str(retry)}
        )


async def reset(scope: str, identity: str) -> None:
    key = _key(scope, identity)
    _local.pop(key, None)
    try:
        await get_redis().delete(key)
    except RedisError:
        logger.warning("Redis is unavailable; could not reset a rate limit")
