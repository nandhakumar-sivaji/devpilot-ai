import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.redis import get_redis
from app.core.telemetry import setup_tracing, trace_requests
from app.database.session import get_engine
from app.middleware.security import SecurityMiddleware


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await get_redis().aclose()
    await get_engine().dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    docs = settings.docs_enabled
    app = FastAPI(
        title="DevPilot AI API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs else None,
    )
    app.add_middleware(SecurityMiddleware)
    register_error_handlers(app)
    app.include_router(router)
    provider = setup_tracing("devpilot-api")
    if provider:
        trace_requests(app, provider)
    return app


app = create_app()
