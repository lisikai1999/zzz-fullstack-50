import aiosqlite
from .config import settings

_db: aiosqlite.Connection | None = None

DDL = """
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    venue_name TEXT NOT NULL,
    event_date TEXT NOT NULL,
    total_seats INTEGER NOT NULL,
    status TEXT DEFAULT 'upcoming',
    sale_start_time TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sections (
    id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL REFERENCES events(id),
    name TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    seats_per_row INTEGER NOT NULL,
    base_price REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS seats (
    id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL REFERENCES events(id),
    section_id TEXT NOT NULL REFERENCES sections(id),
    row_number INTEGER NOT NULL,
    col_number INTEGER NOT NULL,
    seat_label TEXT NOT NULL,
    price REAL NOT NULL,
    is_aisle INTEGER DEFAULT 0,
    center_score REAL DEFAULT 0.0,
    view_score REAL DEFAULT 1.0
);

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    event_id TEXT NOT NULL REFERENCES events(id),
    status TEXT DEFAULT 'pending',
    total_price REAL NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    expires_at TEXT NOT NULL,
    paid_at TEXT
);

CREATE TABLE IF NOT EXISTS order_seats (
    order_id TEXT NOT NULL REFERENCES orders(id),
    seat_id TEXT NOT NULL REFERENCES seats(id),
    price REAL NOT NULL,
    PRIMARY KEY (order_id, seat_id)
);

CREATE INDEX IF NOT EXISTS idx_seats_event_section ON seats(event_id, section_id, row_number, col_number);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status, expires_at);
"""


async def get_db() -> aiosqlite.Connection:
    global _db
    if _db is None:
        _db = await aiosqlite.connect(settings.db_path)
        _db.row_factory = aiosqlite.Row
        await _db.executescript(DDL)
        await _db.execute("PRAGMA journal_mode=WAL")
        await _db.commit()
    return _db


async def close_db():
    global _db
    if _db:
        await _db.close()
        _db = None
