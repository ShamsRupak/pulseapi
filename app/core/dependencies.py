import uuid

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ForbiddenError, RateLimitError, UnauthorizedError
from app.core.redis import check_rate_limit
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User, UserRole
from app.repositories.user import UserRepository

security_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Extract and validate the current user from the JWT token."""
    try:
        payload = decode_token(credentials.credentials)
    except Exception:
        raise UnauthorizedError(detail="Invalid or expired token")

    if payload.get("type") != "access":
        raise UnauthorizedError(detail="Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError(detail="Invalid token payload")

    repo = UserRepository(db)
    user = await repo.get_by_id(uuid.UUID(user_id))
    if not user or not user.is_active:
        raise UnauthorizedError(detail="User not found or deactivated")

    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require the current user to have admin role."""
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError()
    return current_user


async def rate_limit_ip(request: Request) -> None:
    """Rate limit by client IP for general endpoints."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"rate_limit:ip:{client_ip}"
    allowed = await check_rate_limit(key, settings.RATE_LIMIT_PER_MINUTE, 60)
    if not allowed:
        raise RateLimitError()


async def rate_limit_auth(request: Request) -> None:
    """Stricter rate limit for auth endpoints."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"rate_limit:auth:{client_ip}"
    allowed = await check_rate_limit(key, settings.AUTH_RATE_LIMIT_PER_MINUTE, 60)
    if not allowed:
        raise RateLimitError()
