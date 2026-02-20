from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.audit_log import AuditAction
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import TokenResponse, UserCreate
from app.services.audit import record_audit


async def register_user(db: AsyncSession, data: UserCreate) -> User:
    repo = UserRepository(db)
    existing = await repo.get_by_email(data.email)
    if existing:
        raise ConflictError(detail="A user with this email already exists")

    user = await repo.create(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
    )
    await record_audit(db, AuditAction.CREATE, "user", user.id, user.id, "User registered")
    return user


async def login_user(db: AsyncSession, email: str, password: str) -> TokenResponse:
    repo = UserRepository(db)
    user = await repo.get_by_email(email)
    if not user or not verify_password(password, user.hashed_password):
        raise UnauthorizedError(detail="Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError(detail="Account is deactivated")

    access_token = create_access_token(subject=str(user.id), extra_claims={"role": user.role.value})
    refresh_token = create_refresh_token(subject=str(user.id))

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


async def refresh_tokens(db: AsyncSession, refresh_token_str: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token_str)
    except Exception:
        raise UnauthorizedError(detail="Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise UnauthorizedError(detail="Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError(detail="Invalid token payload")

    import uuid as _uuid

    repo = UserRepository(db)
    user = await repo.get_by_id(_uuid.UUID(user_id))
    if not user or not user.is_active:
        raise UnauthorizedError(detail="User not found or deactivated")

    access_token = create_access_token(subject=str(user.id), extra_claims={"role": user.role.value})
    new_refresh_token = create_refresh_token(subject=str(user.id))

    return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)
