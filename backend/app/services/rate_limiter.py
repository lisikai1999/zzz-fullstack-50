import time
import json
from ..redis_client import get_redis
from ..config import settings


async def check_rate_limit(user_id: str, ip: str, cost: int = 1) -> tuple[bool, float]:
    r = await get_redis()
    now = time.time()

    ip_key = f"ratelimit:ip:{ip}:count"
    ip_count = await r.incr(ip_key)
    if ip_count == 1:
        await r.expire(ip_key, 60)
    if ip_count > settings.rate_limit_requests_per_minute:
        ttl = await r.ttl(ip_key)
        return False, float(ttl)

    bucket_key = f"ratelimit:{user_id}:bucket"
    bucket_data = await r.get(bucket_key)

    if bucket_data:
        bucket = json.loads(bucket_data)
    else:
        bucket = {"tokens": settings.token_bucket_capacity, "last_refill": now}

    elapsed = now - bucket["last_refill"]
    bucket["tokens"] = min(
        settings.token_bucket_capacity,
        bucket["tokens"] + elapsed * settings.token_refill_rate,
    )
    bucket["last_refill"] = now

    if bucket["tokens"] >= cost:
        bucket["tokens"] -= cost
        await r.set(bucket_key, json.dumps(bucket), ex=settings.bot_history_window_seconds)
        return True, 0
    else:
        wait = (cost - bucket["tokens"]) / settings.token_refill_rate
        await r.set(bucket_key, json.dumps(bucket), ex=settings.bot_history_window_seconds)
        return False, wait


async def compute_bot_score(user_id: str, ip: str) -> float:
    r = await get_redis()
    score = 0.0

    # Timing regularity detection (extended window, more samples needed)
    history_key = f"ratelimit:{user_id}:history"
    timestamps_raw = await r.lrange(history_key, 0, settings.bot_history_max_entries - 1)
    timestamps = [float(t) for t in timestamps_raw]

    if len(timestamps) >= settings.bot_min_sample_for_timing:
        intervals = [timestamps[i] - timestamps[i + 1] for i in range(len(timestamps) - 1)]
        if intervals:
            mean_interval = sum(intervals) / len(intervals)
            variance = sum((x - mean_interval) ** 2 for x in intervals) / len(intervals)
            if variance < settings.bot_timing_variance_threshold:
                score += 0.4

    # Same IP multiple accounts
    ip_users_key = f"ratelimit:ip:{ip}:users"
    user_count = await r.scard(ip_users_key)
    if user_count and user_count > settings.bot_ip_user_threshold:
        score += 0.3

    # IP request volume
    count_key = f"ratelimit:ip:{ip}:count"
    count = await r.get(count_key)
    if count and int(count) > settings.bot_ip_count_threshold:
        score += 0.3

    # Burst detection: >5 requests in the last 3 seconds
    if len(timestamps) >= 5:
        now = time.time()
        recent_3s = [t for t in timestamps[:10] if now - t < 3.0]
        if len(recent_3s) >= 5:
            score += 0.2

    return min(score, 1.0)


async def record_action(user_id: str, ip: str):
    r = await get_redis()
    now = time.time()

    history_key = f"ratelimit:{user_id}:history"
    await r.lpush(history_key, str(now))
    await r.ltrim(history_key, 0, settings.bot_history_max_entries - 1)
    await r.expire(history_key, settings.bot_history_window_seconds)

    ip_users_key = f"ratelimit:ip:{ip}:users"
    await r.sadd(ip_users_key, user_id)
    await r.expire(ip_users_key, settings.bot_ip_window_seconds)
