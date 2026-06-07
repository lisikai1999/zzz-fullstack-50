import json
from pathlib import Path
from ..redis_client import get_redis
from ..config import settings

LUA_DIR = Path(__file__).parent.parent / "lua"

_scripts: dict[str, object] = {}


async def _load_script(name: str):
    if name not in _scripts:
        r = await get_redis()
        lua_code = (LUA_DIR / f"{name}.lua").read_text()
        _scripts[name] = r.register_script(lua_code)
    return _scripts[name]


async def lock_seats(event_id: str, order_id: str, seat_ids: list[str]) -> dict:
    script = await _load_script("lock_seats")
    r = await get_redis()

    keys = [f"seat:status:{event_id}", f"inventory:{event_id}"]
    lock_keys = [f"seat:lock:{event_id}:{sid}" for sid in seat_ids]
    argv = [order_id, str(settings.lock_ttl_seconds), str(len(seat_ids))] + seat_ids + lock_keys

    result = await script(keys=keys, args=argv, client=r)
    return json.loads(result)


async def release_seats(event_id: str, order_id: str, seat_ids: list[str]) -> dict:
    """Release seats — only succeeds if order_id currently holds the lock."""
    script = await _load_script("release_seats")
    r = await get_redis()

    keys = [f"seat:status:{event_id}", f"inventory:{event_id}"]
    lock_keys = [f"seat:lock:{event_id}:{sid}" for sid in seat_ids]
    argv = [order_id, str(len(seat_ids))] + seat_ids + lock_keys

    result = await script(keys=keys, args=argv, client=r)
    return json.loads(result)


async def release_seats_expired(event_id: str, seat_ids: list[str]) -> dict:
    """System-level release for expired locks (TTL already gone)."""
    script = await _load_script("release_seats")
    r = await get_redis()

    keys = [f"seat:status:{event_id}", f"inventory:{event_id}"]
    lock_keys = [f"seat:lock:{event_id}:{sid}" for sid in seat_ids]
    argv = ["__SYSTEM_EXPIRE__", str(len(seat_ids))] + seat_ids + lock_keys

    result = await script(keys=keys, args=argv, client=r)
    return json.loads(result)


async def confirm_seats(event_id: str, order_id: str, seat_ids: list[str]) -> dict:
    script = await _load_script("confirm_seats")
    r = await get_redis()

    keys = [f"seat:status:{event_id}"]
    lock_keys = [f"seat:lock:{event_id}:{sid}" for sid in seat_ids]
    argv = [order_id, str(len(seat_ids))] + seat_ids + lock_keys

    result = await script(keys=keys, args=argv, client=r)
    return json.loads(result)


async def get_seat_statuses(event_id: str) -> dict[str, str]:
    r = await get_redis()
    return await r.hgetall(f"seat:status:{event_id}")


async def reconcile_inventory(event_id: str) -> int:
    """Recompute inventory counter from seat status hash (source of truth).
    Also detects seats marked 'locked' whose lock key has expired and resets them.
    Returns the corrected available count.
    """
    r = await get_redis()
    statuses = await r.hgetall(f"seat:status:{event_id}")
    available = 0
    for seat_id, status in statuses.items():
        if status == "locked":
            lock_key = f"seat:lock:{event_id}:{seat_id}"
            if not await r.exists(lock_key):
                await r.hset(f"seat:status:{event_id}", seat_id, "available")
                available += 1
            # locked with valid lock key: not available
        elif status == "available":
            available += 1
    await r.set(f"inventory:{event_id}", available)
    return available
