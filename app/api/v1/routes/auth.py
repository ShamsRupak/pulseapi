from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, rate_limit_auth
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.user import (
    RefreshTokenRequest,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)
from app.services.auth import login_user, refresh_tokens, register_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    dependencies=[Depends(rate_limit_auth)],
    summary="Register a new user",
)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    user = await register_user(db, data)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit_auth)],
    summary="Login and get access + refresh tokens",
)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    return await login_user(db, data.email, data.password)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit_auth)],
    summary="Refresh access token using refresh token",
)
async def refresh(data: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    return await refresh_tokens(db, data.refresh_token)


@router.post("/logout", response_model=MessageResponse, summary="Logout (client-side)")
async def logout():
    return MessageResponse(message="Successfully logged out. Please discard your tokens.")


@router.get("/me", response_model=UserResponse, summary="Get current user profile")
async def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)
