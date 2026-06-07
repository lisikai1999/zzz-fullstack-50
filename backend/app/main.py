from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import json

from .database import get_db, close_db
from .redis_client import get_redis, close_redis
from .routers import events, seats
from .routers.orders import router as orders_router
from .routers.queue import router as queue_router
from .routers.auth import router as auth_router
from .tasks import start_expire_checker, stop_expire_checker


ws_connections: dict[str, set[WebSocket]] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_db()
    await get_redis()
    await start_expire_checker()
    yield
    await stop_expire_checker()
    await close_db()
    await close_redis()


app = FastAPI(title="Ticket Booking System", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(events.router)
app.include_router(seats.router)
app.include_router(orders_router)
app.include_router(queue_router)


@app.websocket("/ws/seats/{event_id}")
async def websocket_seats(websocket: WebSocket, event_id: str):
    await websocket.accept()
    ws_connections.setdefault(event_id, set()).add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_connections[event_id].discard(websocket)


async def broadcast_seat_update(event_id: str, seat_id: str, status: str):
    connections = ws_connections.get(event_id, set())
    message = json.dumps({"seat_id": seat_id, "status": status})
    dead = set()
    for ws in connections:
        try:
            await ws.send_text(message)
        except Exception:
            dead.add(ws)
    connections -= dead


@app.get("/api/health")
async def health():
    return {"status": "ok"}
