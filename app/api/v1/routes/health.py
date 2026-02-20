from fastapi import APIRouter
from sqlalchemy import text

from app.core.middleware import get_metrics
from app.core.redis import get_redis
from app.db.session import async_session_factory

router = APIRouter(tags=["Health & Metrics"])


@router.get("/health", summary="Health check (DB + Redis)")
async def health_check():
    status = {"status": "healthy", "database": "ok", "redis": "ok"}

    # Check database
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
    except Exception as e:
        status["database"] = f"error: {type(e).__name__}"
        status["status"] = "degraded"

    # Check Redis
    try:
        r = await get_redis()
        await r.ping()
    except Exception as e:
        status["redis"] = f"error: {type(e).__name__}"
        status["status"] = "degraded"

    return status


@router.get("/metrics", summary="Application metrics")
async def metrics():
    return get_metrics()
