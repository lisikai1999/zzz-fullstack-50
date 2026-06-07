from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel
from ..services.auth import issue_token, verify_token, register_session

router = APIRouter(prefix="/api/auth", tags=["auth"])


class TokenResponse(BaseModel):
    token: str
    user_id: str


@router.post("/token", response_model=TokenResponse)
async def get_token():
    """Issue a new session token with a server-assigned user_id."""
    token, user_id = issue_token()
    await register_session(token, user_id)
    return TokenResponse(token=token, user_id=user_id)


async def require_user(authorization: str = Header(..., alias="X-Auth-Token")) -> str:
    """FastAPI dependency: extracts and validates user_id from token header."""
    user_id = verify_token(authorization)
    if not user_id:
        raise HTTPException(401, "Invalid or expired token")
    return user_id
