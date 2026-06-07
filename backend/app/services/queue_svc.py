import json
from ..redis_client import get_redis
from ..config import settings
from pathlib import Path

LUA_DIR = Path(__file__).parent.parent / "lua"
_scripts: dict[str, object] = {}


async def _load_script(name: str):
    if name not in _scripts:
        r = await get_redis()
        lua_code = (LUA_DIR / f"{name}.lua").read_text()
        _scripts[name] = r.register_script(lua_code)
    return _scripts[name]


async def enter_queue(event_id: str, user_id: str) -> dict:
    script = await _load_script("queue_enter")
    r = await get_redis()

    keys = [
        f"queue:counter:{event_id}",
        f"queue:position:{event_id}:{user_id}",
        f"queue:{event_id}",
    ]
    result = await script(keys=keys, args=[user_id], client=r)
    return json.loads(result)


async def get_queue_status(event_id: str, user_id: str) -> dict:
    r = await get_redis()

    position_key = f"queue:position:{event_id}:{user_id}"
    position = await r.get(position_key)
    if not position:
        return {"position": 0, "estimated_wait_seconds": 0, "admitted": False}

    active_key = f"queue:active:{event_id}"
    is_admitted = await r.sismember(active_key, user_id)

    if is_admitted:
        return {"position": int(position), "estimated_wait_seconds": 0, "admitted": True}

    counter_key = f"queue:counter:{event_id}"
    total = int(await r.get(counter_key) or "0")
    admitted_count = await r.scard(active_key)
    pos = int(position)
    waiting_ahead = max(0, pos - (admitted_count or 0))
    estimated_wait = waiting_ahead * settings.queue_admit_interval // settings.queue_batch_size

    return {"position": pos, "estimated_wait_seconds": estimated_wait, "admitted": False}


async def admit_batch(event_id: str):
    r = await get_redis()
    queue_key = f"queue:{event_id}"
    active_key = f"queue:active:{event_id}"

    for _ in range(settings.queue_batch_size):
        user_id = await r.lpop(queue_key)
        if not user_id:
            break
        await r.sadd(active_key, user_id)
        await r.expire(active_key, 3600)


async def is_admitted(event_id: str, user_id: str) -> bool:
    """Check if user is admitted. If no queue exists for this event, everyone is admitted."""
    r = await get_redis()
    counter_key = f"queue:counter:{event_id}"
    queue_exists = await r.exists(counter_key)
    if not queue_exists:
        return True
    active_key = f"queue:active:{event_id}"
    return await r.sismember(active_key, user_id)
