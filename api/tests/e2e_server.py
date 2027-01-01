"""What the browser tests need: the API on port 8110, an agent worker, the test database and a fresh demo account."""

import asyncio
import atexit
import os
import subprocess
import sys
import threading

import uvicorn
from sqlalchemy import text

from tests import conftest  # first, because it selects the test database

# isort: split

# The browser tests use the real queue, worker and agents. Only the language model is a stand-in.
os.environ.update(OPENAI_API_KEY="stub-key", OPENAI_BASE_URL="http://127.0.0.1:8111/v1", OPENAI_MODEL="stub-model")

from app.core.config import get_settings
from app.core.redis import PREFIX, get_redis
from app.database.session import get_engine, get_sessionmaker
from app.main import app
from app.seed import seed
from tests.ai_stub import Provider


async def prepare() -> None:
    redis = get_redis()
    async for key in redis.scan_iter(f"{PREFIX}rl:*"):
        await redis.delete(key)
    await redis.delete(f"{PREFIX}agent-runs")
    await redis.aclose()
    async with get_sessionmaker()() as db:
        await db.execute(text("SELECT 1"))
        await seed(db)
    await get_engine().dispose()


if __name__ == "__main__":
    get_settings.cache_clear()
    conftest.rebuild_database()
    asyncio.run(prepare())
    provider = uvicorn.Server(uvicorn.Config(Provider().app, host="127.0.0.1", port=8111, log_level="warning"))
    threading.Thread(target=provider.run, daemon=True).start()
    worker = subprocess.Popen([sys.executable, "-m", "app.worker"], cwd=conftest.API_DIR)
    atexit.register(worker.terminate)
    get_redis.cache_clear()
    uvicorn.run(app, host="127.0.0.1", port=8110, log_level="warning", timeout_keep_alive=75)
