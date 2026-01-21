from dataclasses import dataclass
from time import time
from typing import Optional


@dataclass(frozen=True)
class RateLimitResult:
    limit: int
    remaining: int
    reset: int
    allowed: bool


async def check_rate_limit(
    redis,
    api_key_id,
    limit: int,
    window_seconds: int,
    now: Optional[int] = None,
) -> RateLimitResult:
    current_time = int(now or time())
    window_start = (current_time // window_seconds) * window_seconds
    redis_key = f"rl:{api_key_id}:{window_start}"

    pipe = redis.pipeline()
    pipe.incr(redis_key)
    pipe.expire(redis_key, window_seconds)
    current_count, _ = await pipe.execute()

    remaining = max(0, limit - current_count)
    reset = window_start + window_seconds
    allowed = current_count <= limit
    return RateLimitResult(limit=limit, remaining=remaining, reset=reset, allowed=allowed)
