from pydantic import BaseModel
from enum import Enum


class SeatStatus(str, Enum):
    AVAILABLE = "available"
    LOCKED = "locked"
    SOLD = "sold"


class OrderStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class EventStatus(str, Enum):
    UPCOMING = "upcoming"
    ON_SALE = "on_sale"
    SOLD_OUT = "sold_out"


# --- Request schemas ---

class CreateEventRequest(BaseModel):
    name: str
    venue_name: str
    event_date: str
    sections: list["SectionInput"]


class SectionInput(BaseModel):
    name: str
    row_count: int
    seats_per_row: int
    base_price: float


class RecommendRequest(BaseModel):
    count: int
    section_id: str | None = None
    prefer_center: bool = True
    user_id: str | None = None


class CreateOrderRequest(BaseModel):
    event_id: str
    seat_ids: list[str]
    user_id: str


class QueueEnterRequest(BaseModel):
    user_id: str


# --- Response schemas ---

class EventResponse(BaseModel):
    id: str
    name: str
    venue_name: str
    event_date: str
    total_seats: int
    status: str
    sections: list["SectionResponse"] = []


class SectionResponse(BaseModel):
    id: str
    name: str
    row_count: int
    seats_per_row: int
    base_price: float


class SeatResponse(BaseModel):
    id: str
    section_id: str
    row_number: int
    col_number: int
    seat_label: str
    price: float
    is_aisle: bool
    center_score: float
    view_score: float
    status: str


class RecommendCandidate(BaseModel):
    seats: list[str]
    score: float
    row_number: int
    section_id: str
    labels: list[str]


class OrderResponse(BaseModel):
    id: str
    user_id: str
    event_id: str
    status: str
    total_price: float
    created_at: str
    expires_at: str
    seat_ids: list[str] = []


class QueueStatusResponse(BaseModel):
    position: int
    estimated_wait_seconds: int
    admitted: bool
