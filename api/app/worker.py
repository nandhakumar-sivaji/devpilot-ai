"""Celery worker that executes agent runs.

Start it with: python -m app.worker
"""

import asyncio
import contextlib
import logging
import sys
import threading
import uuid
from typing import Any

import redis
from celery import Celery
from celery.signals import worker_ready, worker_shutting_down
from opentelemetry import trace

from app.core.config import get_settings
from app.core.redis import PREFIX, get_redis
from app.core.telemetry import setup_tracing
from app.database.session import get_engine, get_sessionmaker
from app.services import runs

BEAT_SECONDS = 10
_stop = threading.Event()

celery_app = Celery("devpilot", broker=get_settings().redis_url.get_secret_value())
celery_app.conf.update(
    task_default_queue="agent-runs",
    task_ignore_result=True,
    task_serializer="json",
    accept_content=["json"],
    # Keeps DevPilot's keys apart from other programs that use the same Redis server.
    broker_transport_options={"global_keyprefix": PREFIX, "visibility_timeout": 3600},
    broker_connection_retry_on_startup=True,
    worker_prefetch_multiplier=1,
    worker_hijack_root_logger=False,
    worker_enable_remote_control=False,
    worker_send_task_events=False,
)


async def _execute(run_id: uuid.UUID) -> None:
    try:
        await runs.execute(run_id)
    finally:
        # Every task has its own event loop, and open connections belong to one loop.
        await get_engine().dispose()
        await get_redis().aclose()
        for cached in (get_engine, get_sessionmaker, get_redis):
            cached.cache_clear()


@celery_app.task(name="devpilot.execute_run")
def execute_run(run_id: str) -> None:
    asyncio.run(_execute(uuid.UUID(run_id)))
    provider: Any = trace.get_tracer_provider()
    if hasattr(provider, "force_flush"):
        provider.force_flush(5000)


def _beat() -> None:
    """Shows that a worker is alive. The API refuses new runs when this key is missing."""
    client = redis.Redis.from_url(get_settings().redis_url.get_secret_value(), protocol=2, socket_timeout=5)
    while not _stop.is_set():
        try:
            client.set(runs.WORKER_KEY, "1", ex=BEAT_SECONDS * 3)
        except redis.RedisError:
            logging.getLogger("devpilot.worker").warning("Redis did not answer")
        _stop.wait(BEAT_SECONDS)
    with contextlib.suppress(redis.RedisError):
        client.delete(runs.WORKER_KEY)


@worker_ready.connect
def _started(**_: Any) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    setup_tracing("devpilot-worker")
    threading.Thread(target=_beat, daemon=True).start()


@worker_shutting_down.connect
def _stopping(**_: Any) -> None:
    _stop.set()


def main() -> None:
    # The module runs as __main__ here. The import gives the same app that the API uses.
    from app.worker import celery_app as application

    # Celery supports only the solo pool on Windows. It runs one task at a time.
    pool = ["--pool=solo"] if sys.platform == "win32" else ["--pool=prefork", "--concurrency=2"]
    # Workers do not need to know each other. Without gossip the queue also works with Redis 5.
    application.worker_main(["worker", *pool, "--loglevel=INFO", "--without-gossip", "--without-mingle"])


if __name__ == "__main__":
    main()
