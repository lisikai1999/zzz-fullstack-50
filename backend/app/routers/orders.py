from fastapi import APIRouter, HTTPException, Request, Depends, Header
from typing import Optional
from ..models import CreateOrderRequest, OrderResponse
from ..services.order_svc import create_order, pay_order, cancel_order, get_order
from ..services.queue_svc import is_admitted
from ..services.rate_limiter import check_rate_limit, record_action, compute_bot_score
from ..services.auth import verify_token

router = APIRouter(prefix="/api/orders", tags=["orders"])


def _resolve_user(req_user_id: str, token_header: Optional[str]) -> str:
    """Prefer server-issued token identity over client-supplied user_id."""
    if token_header:
        uid = verify_token(token_header)
        if uid:
            return uid
    return req_user_id


@router.post("", response_model=OrderResponse)
async def create_order_endpoint(
    req: CreateOrderRequest,
    request: Request,
    x_auth_token: Optional[str] = Header(None),
):
    user_id = _resolve_user(req.user_id, x_auth_token)
    ip = request.client.host if request.client else "unknown"

    await record_action(user_id, ip)

    bot_score = await compute_bot_score(user_id, ip)
    if bot_score >= 0.7:
        raise HTTPException(403, "Suspicious activity detected")

    allowed, retry_after = await check_rate_limit(user_id, ip, cost=5)
    if not allowed:
        raise HTTPException(429, f"Rate limited. Retry after {retry_after:.1f}s")

    admitted = await is_admitted(req.event_id, user_id)
    if not admitted:
        raise HTTPException(403, "Not admitted from queue. Please enter the queue first.")

    try:
        return await create_order(req.event_id, req.seat_ids, user_id)
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order_endpoint(order_id: str):
    try:
        return await get_order(order_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/{order_id}/pay", response_model=OrderResponse)
async def pay_order_endpoint(order_id: str):
    try:
        return await pay_order(order_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.delete("/{order_id}", response_model=OrderResponse)
async def cancel_order_endpoint(order_id: str):
    try:
        return await cancel_order(order_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
