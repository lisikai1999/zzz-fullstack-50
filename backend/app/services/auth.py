import hashlib
import hmac
import time
import uuid
import json
from ..redis_client import get_redis

SECRET_KEY = "ticket-booking-secret-key-change-in-production"
TOKEN_TTL = 3600  # 1 hour


def _compute_sig(payload: str) -> str:
    return hmac.HMAC(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()[:16]


def issue_token(user_id: str | None = None) -> tuple[str, str]:
    """Issue a signed session token. Returns (token, user_id)."""
    if not user_id:
        user_id = f"u_{uuid.uuid4().hex[:12]}"
    issued_at = int(time.time())
    payload = json.dumps({"uid": user_id, "iat": issued_at}, separators=(",", ":"))
    sig = _compute_sig(payload)
    token = f"{payload}.{sig}"
    return token, user_id


def verify_token(token: str) -> str | None:
    """Verify a signed token. Returns user_id if valid, None if invalid."""
    try:
        parts = token.rsplit(".", 1)
        if len(parts) != 2:
            return None
        payload, sig = parts
        expected_sig = _compute_sig(payload)
        if not hmac.compare_digest(sig, expected_sig):
            return None
        data = json.loads(payload)
        if time.time() - data["iat"] > TOKEN_TTL:
            return None
        return data["uid"]
    except Exception:
        return None


async def register_session(token: str, user_id: str):
    """Store active session in Redis for server-side validation."""
    r = await get_redis()
    await r.set(f"session:{user_id}", token, ex=TOKEN_TTL)


async def validate_session(user_id: str, token: str) -> bool:
    """Verify the token matches the server-stored session."""
    r = await get_redis()
    stored = await r.get(f"session:{user_id}")
    if not stored:
        return True
    return hmac.compare_digest(stored, token)
