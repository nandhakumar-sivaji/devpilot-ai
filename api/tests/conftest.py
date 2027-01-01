"""Tests run against the real devpilot_db_test database, never the development one."""

import os
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

from dotenv import dotenv_values

API_DIR = Path(__file__).resolve().parents[1]
_local = dotenv_values(API_DIR / ".env")
_url = os.environ.get("TEST_DATABASE_URL")
if not _url:
    _url = f"{os.environ.get('DATABASE_URL') or _local['DATABASE_URL']}_test"
assert _url.endswith("_test"), "Tests only run against a database whose name ends in _test"

# Set before the application is imported, because it reads its settings once.
os.environ.update(
    ENVIRONMENT="test",
    DATABASE_URL=_url,
    REDIS_URL=os.environ.get("TEST_REDIS_URL", "redis://127.0.0.1:6379/4"),
    SECRET_KEY="test-only-secret-key-that-is-long-enough",
    WEB_URL=os.environ.get("TEST_WEB_URL", "http://localhost:3100"),
    EMAIL_PROVIDER="console",
    DEMO_USER_PASSWORD="seed-only-Password-1",
    # Keys from the developer's own .env never reach a test.
    DEVPILOT_ENV_FILE="",
)

for _name in ("OPENAI_API_KEY", "OPENAI_BASE_URL", "GITHUB_APP_ID", "OTEL_ENDPOINT", "LANGFUSE_PUBLIC_KEY"):
    os.environ.pop(_name, None)

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.redis import PREFIX, get_redis
from app.database.base import Base
from app.database.session import get_engine, get_sessionmaker
from app.main import app

PASSWORD = "correct-Horse-42"


def rebuild_database() -> None:
    config = Config(str(API_DIR / "alembic.ini"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    rebuild_database()


@pytest_asyncio.fixture(autouse=True)
async def clean(tmp_path: Path) -> AsyncIterator[None]:
    get_settings().outbox_dir = tmp_path / "outbox"
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    async with get_engine().begin() as connection:
        await connection.execute(text(f"TRUNCATE {tables} CASCADE"))
    redis = get_redis()
    keys = [key async for key in redis.scan_iter(f"{PREFIX}rl:*")]
    if keys:
        await redis.delete(*keys)
    yield


@pytest_asyncio.fixture(scope="session", autouse=True)
async def close_pools() -> AsyncIterator[None]:
    yield
    await get_redis().aclose()
    await get_engine().dispose()


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session


class Browser(AsyncClient):
    """Keeps cookies and sends the CSRF header, as the web app does."""

    async def request(self, method, url, **kwargs):  # type: ignore[no-untyped-def]
        headers = dict(kwargs.pop("headers", None) or {})
        token = self.cookies.get("dp_csrf")
        if token and method not in ("GET", "HEAD"):
            headers.setdefault("X-CSRF-Token", token)
        return await super().request(method, url, headers=headers, **kwargs)


def new_browser() -> Browser:
    return Browser(transport=ASGITransport(app=app, raise_app_exceptions=False), base_url="http://testserver/api/v1")


@pytest_asyncio.fixture
async def browser() -> AsyncIterator[Browser]:
    async with new_browser() as client:
        yield client


Register = Callable[..., Awaitable[Browser]]


@pytest_asyncio.fixture
async def signed_up() -> AsyncIterator[Register]:
    opened: list[Browser] = []

    async def create(name: str = "ada") -> Browser:
        client = new_browser()
        opened.append(client)
        response = await client.post(
            "/auth/register",
            json={"full_name": name.title(), "email": f"{name}@example.com", "password": PASSWORD},
        )
        assert response.status_code == 201, response.text
        client.org_id = response.json()["organizations"][0]["id"]  # type: ignore[attr-defined]
        client.user_id = response.json()["user"]["id"]  # type: ignore[attr-defined]
        return client

    yield create
    for client in opened:
        await client.aclose()
