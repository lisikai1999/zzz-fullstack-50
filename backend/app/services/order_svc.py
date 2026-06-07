import uuid
from datetime import datetime, timedelta, timezone
from ..database import get_db
from ..redis_client import get_redis
from ..config import settings
from ..models import OrderResponse
from .inventory import lock_seats, release_seats, confirm_seats


async def create_order(event_id: str, seat_ids: list[str], user_id: str) -> OrderResponse:
    order_id = str(uuid.uuid4())

    result = await lock_seats(event_id, order_id, seat_ids)
    if not result.get("ok"):
        raise ValueError(result.get("error", "lock_failed") + ": " + result.get("seat_id", ""))

    db = await get_db()
    r = await get_redis()

    prices = []
    for sid in seat_ids:
        cursor = await db.execute("SELECT price FROM seats WHERE id = ?", (sid,))
        row = await cursor.fetchone()
        prices.append(row["price"] if row else 0)

    total_price = sum(prices)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=settings.order_expire_seconds)
    now_str = now.isoformat()
    expires_str = expires_at.isoformat()

    await db.execute(
        "INSERT INTO orders (id, user_id, event_id, status, total_price, created_at, expires_at) VALUES (?, ?, ?, 'pending', ?, ?, ?)",
        (order_id, user_id, event_id, total_price, now_str, expires_str),
    )
    for sid, price in zip(seat_ids, prices):
        await db.execute(
            "INSERT INTO order_seats (order_id, seat_id, price) VALUES (?, ?, ?)",
            (order_id, sid, price),
        )
    await db.commit()

    await r.zadd("orders:expiring", {order_id: expires_at.timestamp()})

    return OrderResponse(
        id=order_id, user_id=user_id, event_id=event_id,
        status="pending", total_price=total_price,
        created_at=now_str, expires_at=expires_str, seat_ids=seat_ids,
    )


async def pay_order(order_id: str) -> OrderResponse:
    db = await get_db()
    r = await get_redis()

    cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order = await cursor.fetchone()
    if not order:
        raise ValueError("order_not_found")
    if order["status"] != "pending":
        raise ValueError(f"order_not_pending: {order['status']}")

    cursor2 = await db.execute("SELECT seat_id FROM order_seats WHERE order_id = ?", (order_id,))
    seat_rows = await cursor2.fetchall()
    seat_ids = [r["seat_id"] for r in seat_rows]

    result = await confirm_seats(order["event_id"], order_id, seat_ids)
    if not result.get("ok"):
        raise ValueError("confirm_failed")

    now_str = datetime.now(timezone.utc).isoformat()
    await db.execute(
        "UPDATE orders SET status = 'paid', paid_at = ? WHERE id = ?",
        (now_str, order_id),
    )
    await db.commit()
    await r.zrem("orders:expiring", order_id)

    return OrderResponse(
        id=order_id, user_id=order["user_id"], event_id=order["event_id"],
        status="paid", total_price=order["total_price"],
        created_at=order["created_at"], expires_at=order["expires_at"],
        seat_ids=seat_ids,
    )


async def cancel_order(order_id: str) -> OrderResponse:
    db = await get_db()
    r = await get_redis()

    cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order = await cursor.fetchone()
    if not order:
        raise ValueError("order_not_found")
    if order["status"] not in ("pending",):
        raise ValueError(f"cannot_cancel: {order['status']}")

    cursor2 = await db.execute("SELECT seat_id FROM order_seats WHERE order_id = ?", (order_id,))
    seat_rows = await cursor2.fetchall()
    seat_ids = [r["seat_id"] for r in seat_rows]

    await release_seats(order["event_id"], order_id, seat_ids)

    await db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
    await db.commit()
    await r.zrem("orders:expiring", order_id)

    return OrderResponse(
        id=order_id, user_id=order["user_id"], event_id=order["event_id"],
        status="cancelled", total_price=order["total_price"],
        created_at=order["created_at"], expires_at=order["expires_at"],
        seat_ids=seat_ids,
    )


async def get_order(order_id: str) -> OrderResponse:
    db = await get_db()
    cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order = await cursor.fetchone()
    if not order:
        raise ValueError("order_not_found")

    cursor2 = await db.execute("SELECT seat_id FROM order_seats WHERE order_id = ?", (order_id,))
    seat_rows = await cursor2.fetchall()
    seat_ids = [r["seat_id"] for r in seat_rows]

    return OrderResponse(
        id=order_id, user_id=order["user_id"], event_id=order["event_id"],
        status=order["status"], total_price=order["total_price"],
        created_at=order["created_at"], expires_at=order["expires_at"],
        seat_ids=seat_ids,
    )
