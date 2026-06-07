import uuid
from fastapi import APIRouter, HTTPException
from ..database import get_db
from ..redis_client import get_redis
from ..models import CreateEventRequest, EventResponse, SectionResponse

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/events", response_model=EventResponse)
async def create_event(req: CreateEventRequest):
    db = await get_db()
    r = await get_redis()

    event_id = str(uuid.uuid4())
    total_seats = sum(s.row_count * s.seats_per_row for s in req.sections)

    await db.execute(
        "INSERT INTO events (id, name, venue_name, event_date, total_seats, status) VALUES (?, ?, ?, ?, ?, 'on_sale')",
        (event_id, req.name, req.venue_name, req.event_date, total_seats),
    )

    sections_out = []
    for sec in req.sections:
        section_id = str(uuid.uuid4())
        await db.execute(
            "INSERT INTO sections (id, event_id, name, row_count, seats_per_row, base_price) VALUES (?, ?, ?, ?, ?, ?)",
            (section_id, event_id, sec.name, sec.row_count, sec.seats_per_row, sec.base_price),
        )

        center = (sec.seats_per_row - 1) / 2.0
        max_dist = center if center > 0 else 1.0

        for row in range(1, sec.row_count + 1):
            for col in range(1, sec.seats_per_row + 1):
                seat_id = f"{event_id}:{section_id}:{row}:{col}"
                seat_label = f"{chr(64 + row)}{col}"
                center_score = round(1.0 - abs(col - 1 - center) / max_dist, 3)
                is_aisle = 1 if col == 1 or col == sec.seats_per_row else 0
                view_score = round(1.0 - 0.3 * (row - 1) / max(sec.row_count - 1, 1), 3)

                await db.execute(
                    "INSERT INTO seats (id, event_id, section_id, row_number, col_number, seat_label, price, is_aisle, center_score, view_score) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (seat_id, event_id, section_id, row, col, seat_label, sec.base_price, is_aisle, center_score, view_score),
                )
                await r.hset(f"seat:status:{event_id}", seat_id, "available")

        sections_out.append(SectionResponse(
            id=section_id, name=sec.name, row_count=sec.row_count,
            seats_per_row=sec.seats_per_row, base_price=sec.base_price,
        ))

    await db.commit()
    await r.set(f"inventory:{event_id}", total_seats)

    return EventResponse(
        id=event_id, name=req.name, venue_name=req.venue_name,
        event_date=req.event_date, total_seats=total_seats,
        status="on_sale", sections=sections_out,
    )
