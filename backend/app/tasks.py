import asyncio
import time
from .redis_client import get_redis
from .database import get_db
from .config import settings
from .services.inventory import release_seats_expired, reconcile_inventory

_task: asyncio.Task | None = None


async def _expire_loop():
    while True:
        try:
            r = await get_redis()
            db = await get_db()
            now = time.time()

            expired_orders = await r.zrangebyscore("orders:expiring", "-inf", str(now))

            for order_id in expired_orders:
                cursor = await db.execute(
                    "SELECT event_id, status FROM orders WHERE id = ?", (order_id,)
                )
                order = await cursor.fetchone()
                if not order or order["status"] != "pending":
                    await r.zrem("orders:expiring", order_id)
                    continue

                cursor2 = await db.execute(
                    "SELECT seat_id FROM order_seats WHERE order_id = ?", (order_id,)
                )
                seat_rows = await cursor2.fetchall()
                seat_ids = [row["seat_id"] for row in seat_rows]

                await release_seats_expired(order["event_id"], seat_ids)
                await db.execute(
                    "UPDATE orders SET status = 'expired' WHERE id = ?", (order_id,)
                )
                await db.commit()
                await r.zrem("orders:expiring", order_id)

            # Reconcile inventory counters for all active events
            event_cursor = await db.execute(
                "SELECT id FROM events WHERE status = 'on_sale'"
            )
            active_events = await event_cursor.fetchall()
            for ev in active_events:
                await reconcile_inventory(ev["id"])

        except Exception:
            pass

        await asyncio.sleep(settings.expire_check_interval)


async def start_expire_checker():
    global _task
    _task = asyncio.create_task(_expire_loop())


async def stop_expire_checker():
    global _task
    if _task:
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
        _task = None
