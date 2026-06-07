from fastapi import APIRouter, HTTPException, Request
from ..models import QueueEnterRequest, QueueStatusResponse
from ..services.queue_svc import enter_queue, get_queue_status
from ..services.rate_limiter import check_rate_limit, record_action, compute_bot_score

router = APIRouter(prefix="/api/events", tags=["queue"])


@router.post("/{event_id}/queue/enter", response_model=QueueStatusResponse)
async def enter_queue_endpoint(event_id: str, req: QueueEnterRequest, request: Request):
    ip = request.client.host if request.client else "unknown"

    await record_action(req.user_id, ip)

    bot_score = await compute_bot_score(req.user_id, ip)
    if bot_score >= 0.7:
        raise HTTPException(403, "Suspicious activity detected. Please verify you are human.")

    allowed, retry_after = await check_rate_limit(req.user_id, ip, cost=3)
    if not allowed:
        raise HTTPException(429, detail=f"Rate limited. Retry after {retry_after:.1f}s")

    result = await enter_queue(event_id, req.user_id)
    if not result.get("ok"):
        if result.get("error") == "already_in_queue":
            status = await get_queue_status(event_id, req.user_id)
            return QueueStatusResponse(**status)
        raise HTTPException(400, result.get("error", "queue_error"))

    return QueueStatusResponse(
        position=result["position"],
        estimated_wait_seconds=result["position"] * 5 // 20,
        admitted=False,
    )


@router.get("/{event_id}/queue/status", response_model=QueueStatusResponse)
async def queue_status_endpoint(event_id: str, user_id: str):
    status = await get_queue_status(event_id, user_id)
    return QueueStatusResponse(**status)
