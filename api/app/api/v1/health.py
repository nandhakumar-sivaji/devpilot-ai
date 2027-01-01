from fastapi import APIRouter
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.redis import get_redis
from app.database.session import get_engine
from app.services.runs import worker_online

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready() -> JSONResponse:
    checks = {"database": "ok", "redis": "ok"}
    try:
        async with get_engine().connect() as connection:
            await connection.execute(text("select 1 from users limit 1"))
    except (SQLAlchemyError, OSError):
        checks["database"] = "unavailable"
    try:
        await get_redis().ping()  # type: ignore[misc]
    except RedisError:
        checks["redis"] = "unavailable"
    healthy = all(v == "ok" for v in checks.values())
    # Everything except the assistants works without the worker, so it does not affect the status.
    checks["worker"] = "ok" if await worker_online() else "offline"
    return JSONResponse({"status": "ok" if healthy else "degraded", "checks": checks}, 200 if healthy else 503)
