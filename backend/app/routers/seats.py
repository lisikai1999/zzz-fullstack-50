from fastapi import APIRouter, HTTPException
from ..database import get_db
from ..redis_client import get_redis
from ..models import SeatResponse, EventResponse, SectionResponse, RecommendRequest, RecommendCandidate
from ..services.seat_selector import recommend_seats
from ..services.queue_svc import is_admitted

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventResponse])
async def list_events():
    db = await get_db()
    cursor = await db.execute("SELECT * FROM events ORDER BY event_date")
    rows = await cursor.fetchall()
    events = []
    for row in rows:
        cursor2 = await db.execute("SELECT * FROM sections WHERE event_id = ?", (row["id"],))
        sections = [SectionResponse(**dict(s)) for s in await cursor2.fetchall()]
        events.append(EventResponse(**dict(row), sections=sections))
    return events


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(event_id: str):
    db = await get_db()
    cursor = await db.execute("SELECT * FROM events WHERE id = ?", (event_id,))
    row = await cursor.fetchone()
    if not row:
        from fastapi import HTTPException
        raise HTTPException(404, "Event not found")
    cursor2 = await db.execute("SELECT * FROM sections WHERE event_id = ?", (event_id,))
    sections = [SectionResponse(**dict(s)) for s in await cursor2.fetchall()]
    return EventResponse(**dict(row), sections=sections)


@router.get("/{event_id}/seats", response_model=list[SeatResponse])
async def get_seats(event_id: str):
    db = await get_db()
    r = await get_redis()

    cursor = await db.execute(
        "SELECT * FROM seats WHERE event_id = ? ORDER BY section_id, row_number, col_number",
        (event_id,),
    )
    rows = await cursor.fetchall()
    statuses = await r.hgetall(f"seat:status:{event_id}")

    result = []
    for row in rows:
        d = dict(row)
        d["status"] = statuses.get(d["id"], "available")
        d["is_aisle"] = bool(d["is_aisle"])
        result.append(SeatResponse(**d))
    return result


@router.post("/{event_id}/seats/recommend", response_model=list[RecommendCandidate])
async def recommend_seats_endpoint(event_id: str, req: RecommendRequest):
    if req.user_id:
        admitted = await is_admitted(event_id, req.user_id)
        if not admitted:
            raise HTTPException(403, "Not admitted from queue. Please enter the queue first.")
    return await recommend_seats(event_id, req.count, req.section_id, req.prefer_center)
