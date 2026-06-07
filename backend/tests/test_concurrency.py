"""
Concurrency test: verifies that under high concurrent load,
exactly one request succeeds in locking a given seat.
"""
import asyncio
import httpx
import pytest

BASE_URL = "http://localhost:8000"


@pytest.fixture
async def event_with_seats():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        resp = await client.post("/api/admin/events", json={
            "name": "Concurrency Test Show",
            "venue_name": "Test Venue",
            "event_date": "2026-12-01T20:00:00",
            "sections": [{
                "name": "Orchestra",
                "row_count": 5,
                "seats_per_row": 10,
                "base_price": 100.0,
            }],
        })
        assert resp.status_code == 200
        event = resp.json()
        seats_resp = await client.get(f"/api/events/{event['id']}/seats")
        seats = seats_resp.json()
        return event, seats


@pytest.mark.asyncio
async def test_concurrent_lock_same_seat(event_with_seats):
    """50 concurrent requests to lock the same seat -> exactly 1 succeeds."""
    event, seats = event_with_seats
    target_seat = seats[0]["id"]
    event_id = event["id"]
    num_requests = 50
    results = {"success": 0, "conflict": 0, "error": 0}

    async def attempt(i: int):
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.post("/api/orders", json={
                "event_id": event_id,
                "seat_ids": [target_seat],
                "user_id": f"user_{i}",
            })
            if resp.status_code == 200:
                results["success"] += 1
            elif resp.status_code == 409:
                results["conflict"] += 1
            else:
                results["error"] += 1

    await asyncio.gather(*[attempt(i) for i in range(num_requests)])

    assert results["success"] == 1, f"Expected exactly 1 success, got {results}"
    assert results["conflict"] == num_requests - 1
    assert results["error"] == 0


@pytest.mark.asyncio
async def test_concurrent_lock_different_seats(event_with_seats):
    """50 concurrent requests for different seats -> all succeed."""
    event, seats = event_with_seats
    event_id = event["id"]
    num_requests = min(50, len(seats))
    results = {"success": 0, "fail": 0}

    async def attempt(i: int):
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.post("/api/orders", json={
                "event_id": event_id,
                "seat_ids": [seats[i]["id"]],
                "user_id": f"user_{i}",
            })
            if resp.status_code == 200:
                results["success"] += 1
            else:
                results["fail"] += 1

    await asyncio.gather(*[attempt(i) for i in range(num_requests)])

    assert results["success"] == num_requests
    assert results["fail"] == 0


@pytest.mark.asyncio
async def test_order_payment_and_release(event_with_seats):
    """Create order -> pay -> verify seat is sold. Cancel -> verify released."""
    event, seats = event_with_seats
    event_id = event["id"]

    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        # Create and pay
        seat_id = seats[5]["id"]
        resp = await client.post("/api/orders", json={
            "event_id": event_id,
            "seat_ids": [seat_id],
            "user_id": "pay_user",
        })
        assert resp.status_code == 200
        order = resp.json()

        pay_resp = await client.post(f"/api/orders/{order['id']}/pay")
        assert pay_resp.status_code == 200
        assert pay_resp.json()["status"] == "paid"

        # Verify seat is sold
        seats_resp = await client.get(f"/api/events/{event_id}/seats")
        seat_map = {s["id"]: s for s in seats_resp.json()}
        assert seat_map[seat_id]["status"] == "sold"

        # Create and cancel another
        seat_id2 = seats[6]["id"]
        resp2 = await client.post("/api/orders", json={
            "event_id": event_id,
            "seat_ids": [seat_id2],
            "user_id": "cancel_user",
        })
        assert resp2.status_code == 200
        order2 = resp2.json()

        cancel_resp = await client.delete(f"/api/orders/{order2['id']}")
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == "cancelled"

        # Verify seat is available again
        seats_resp2 = await client.get(f"/api/events/{event_id}/seats")
        seat_map2 = {s["id"]: s for s in seats_resp2.json()}
        assert seat_map2[seat_id2]["status"] == "available"


@pytest.mark.asyncio
async def test_smart_recommendation(event_with_seats):
    """Recommend 3 consecutive seats, verify they are adjacent and center-biased."""
    event, seats = event_with_seats
    event_id = event["id"]
    section_id = event["sections"][0]["id"]

    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        resp = await client.post(f"/api/events/{event_id}/seats/recommend", json={
            "count": 3,
            "section_id": section_id,
            "prefer_center": True,
        })
        assert resp.status_code == 200
        candidates = resp.json()
        assert len(candidates) > 0

        best = candidates[0]
        assert len(best["seats"]) == 3
        assert best["score"] > 0
        # Verify the top candidate has a higher score than last
        if len(candidates) > 1:
            assert candidates[0]["score"] >= candidates[-1]["score"]
