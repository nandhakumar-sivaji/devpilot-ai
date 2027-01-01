"""Starts, executes and records agent runs."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from opentelemetry import trace
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import State, Workflow
from app.agents.llm import LLM, AgentError
from app.agents.registry import AGENTS, COORDINATOR
from app.core.config import get_settings
from app.core.errors import AppError, NotFound
from app.core.redis import PREFIX, get_redis
from app.database.session import get_sessionmaker
from app.integrations.github import GitHubError, GitHubRepository
from app.models import (
    AgentRun,
    ArchitectureDesign,
    Conversation,
    Message,
    Project,
    Repository,
    Requirement,
    UsageRecord,
)
from app.repositories import tenant
from app.services.logs import activity
from app.utils.redact import redact_value

logger = logging.getLogger("devpilot.runs")
tracer = trace.get_tracer("devpilot.runs")

WORKER_KEY = f"{PREFIX}worker"
QUEUE_MINUTES = 15
HISTORY_MESSAGES = 10


async def worker_online() -> bool:
    try:
        return bool(await get_redis().exists(WORKER_KEY))
    except Exception:
        return False


def send(run_id: uuid.UUID) -> None:
    from app.worker import execute_run

    execute_run.delay(str(run_id))


async def ensure_ready() -> None:
    if get_settings().openai_api_key is None:
        raise AppError(
            "The assistants need an AI provider. Add OPENAI_API_KEY to api/.env and restart DevPilot AI.",
            status=503,
            code="ai_not_configured",
        )
    if not await worker_online():
        raise AppError(
            "The agent worker is not running. Start it with scripts\\start.ps1.", status=503, code="worker_offline"
        )


async def expire_stale(db: AsyncSession, org_id: uuid.UUID) -> None:
    """Closes runs that a stopped worker left behind, so nobody waits for them."""
    now = datetime.now(UTC)
    too_long = timedelta(seconds=get_settings().agent_timeout_seconds + 60)
    stale = (AgentRun.status == "running") & (AgentRun.started_at < now - too_long) | (AgentRun.status == "queued") & (
        AgentRun.created_at < now - timedelta(minutes=QUEUE_MINUTES)
    )
    await db.execute(
        update(AgentRun)
        .where(AgentRun.organization_id == org_id, stale)
        .values(status="failed", error="The worker stopped before this run finished. Try again.", finished_at=now)
    )
    await db.commit()


async def runs_today(db: AsyncSession, org_id: uuid.UUID) -> int:
    start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return await tenant.count(db, AgentRun, org_id, AgentRun.created_at >= start, ~AgentRun.is_sample)


async def create(
    db: AsyncSession,
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    agent: str,
    data: dict[str, Any],
    title: str,
    project_id: uuid.UUID | None = None,
) -> AgentRun:
    """Adds a queued run. The caller commits and then calls dispatch."""
    settings = get_settings()
    # Held until the commit, so that parallel requests cannot pass the limits together.
    await db.execute(text("select pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": f"runs:{org_id}"})
    if await runs_today(db, org_id) >= settings.ai_daily_run_limit:
        raise AppError("This workspace has used its agent runs for today.", status=429, code="daily_limit")
    active = await tenant.count(db, AgentRun, org_id, AgentRun.status.in_(("queued", "running")))
    if active >= settings.ai_max_active_runs:
        raise AppError("Wait until one of the current runs has finished.", status=429, code="too_many_runs")
    cleaned, removed = redact_value(data)
    run = AgentRun(
        organization_id=org_id,
        user_id=user_id,
        project_id=project_id,
        agent=agent,
        title=title[:200],
        input=cleaned,
        steps=[{"name": "Secret filter", "ms": 0, "detail": f"Removed {removed} value(s)"}] if removed else [],
    )
    db.add(run)
    await db.flush()
    return run


async def dispatch(db: AsyncSession, run: AgentRun) -> None:
    try:
        await asyncio.to_thread(send, run.id)
    except Exception as exc:
        logger.error("could not queue run=%s error=%s", run.id, type(exc).__name__)
        run.status, run.error, run.finished_at = "failed", "The run could not be queued.", datetime.now(UTC)
        await db.commit()
        raise AppError("The run could not be queued. Check Redis.", status=503, code="queue_unavailable") from exc


async def project_context(db: AsyncSession, run: AgentRun) -> str:
    """What the workspace already knows about the project: its description and its latest saved results."""
    if run.project_id is None:
        return ""
    project = await tenant.fetch(db, Project, run.organization_id, run.project_id, "Project")
    lines = [f"Name: {project.name}", f"Description: {project.description}", f"Technology: {project.tech_stack}"]
    for label, model in (("Requirements", Requirement), ("Architecture", ArchitectureDesign)):
        entity: Any = model
        rows = await db.scalars(
            select(entity)
            .where(entity.organization_id == run.organization_id, entity.project_id == run.project_id)
            .order_by(entity.created_at.desc())
            .limit(3)
        )
        lines += [f"{label}: {row.title}. {str(row.result.get('summary', ''))[:600]}" for row in rows]
    return "\n".join(lines)


async def chat_history(db: AsyncSession, run: AgentRun) -> list[dict[str, str]]:
    conversation_id = run.input.get("conversation_id")
    if not conversation_id:
        return []
    rows = await db.scalars(
        select(Message)
        .where(
            Message.conversation_id == uuid.UUID(conversation_id),
            Message.agent_run_id.is_distinct_from(run.id),
            Message.created_at < run.created_at,
        )
        .order_by(Message.created_at.desc())
        .limit(HISTORY_MESSAGES)
    )
    return [{"role": m.role, "content": m.content[:4000]} for m in reversed(list(rows))]


async def execute(run_id: uuid.UUID) -> None:
    """Runs in the worker. A run is claimed once, so a task that arrives twice does nothing the second time."""
    async with get_sessionmaker()() as db:
        claimed = await db.scalar(
            update(AgentRun)
            .where(AgentRun.id == run_id, AgentRun.status == "queued")
            .values(status="running", started_at=func.now())
            .returning(AgentRun.id)
        )
        await db.commit()
        if claimed is None:
            return
        run = await db.get_one(AgentRun, run_id)
        with tracer.start_as_current_span("agent run") as span:
            span.set_attribute("devpilot.agent", run.agent)
            span.set_attribute("devpilot.run_id", str(run.id))
            try:
                async with asyncio.timeout(get_settings().agent_timeout_seconds):
                    state = await _work(db, run)
                _save(db, run, state)
                run.status = "succeeded"
                run.finished_at = datetime.now(UTC)
                await db.commit()
            except TimeoutError:
                await _fail(db, run_id, "The run took too long and was stopped. Try again with less text.")
            except (AgentError, GitHubError, NotFound) as exc:
                await _fail(db, run_id, str(exc))
            except Exception:
                logger.exception("run failed run=%s", run_id)
                await _fail(db, run_id, "Something went wrong while the agent was working. Try again.")
            span.set_attribute("devpilot.status", run.status)


async def _work(db: AsyncSession, run: AgentRun) -> State:
    async def on_usage(agent: str, model: str, sent: int, received: int) -> None:
        run.model = model
        run.input_tokens += sent
        run.output_tokens += received
        db.add(
            UsageRecord(
                organization_id=run.organization_id,
                user_id=run.user_id,
                agent_run_id=run.id,
                agent=agent,
                model=model,
                input_tokens=sent,
                output_tokens=received,
            )
        )
        await db.commit()

    async def on_step(step: dict[str, Any]) -> None:
        # Saved at once, so that the page can show the progress.
        run.steps = [*run.steps, step]
        await db.commit()

    state: State = {
        "agent": "" if run.agent == COORDINATOR else run.agent,
        "input": dict(run.input),
        "project": await project_context(db, run),
        "history": await chat_history(db, run),
    }
    repo = None
    if run.input.get("repository_id"):
        repository_id = uuid.UUID(run.input["repository_id"])
        row = await tenant.fetch(db, Repository, run.organization_id, repository_id, "Repository")
        repo = GitHubRepository(row.full_name, row.default_branch, run.organization_id)
    llm = LLM(on_usage)
    try:
        return await Workflow(llm, on_step, repo).run(state)
    finally:
        await llm.close()
        if repo:
            await repo.client.aclose()


def _save(db: AsyncSession, run: AgentRun, state: State) -> None:
    reply = state.get("reply", "")
    if not reply:
        agent = AGENTS[state["agent"]]
        result = state["result"].model_dump(mode="json")
        title = (result.get("title") or run.title).strip()[:200]
        artifact_id = uuid.uuid4()
        db.add(
            agent.model(
                id=artifact_id,
                organization_id=run.organization_id,
                project_id=run.project_id,
                agent_run_id=run.id,
                created_by=run.user_id,
                title=title,
                input=state["input"],
                result=result,
            )
        )
        run.title = title
        link = f"{agent.page}/{artifact_id}"
        summary = f"{agent.activity}: {title}"
        activity(db, run.organization_id, run.user_id, f"agent.{agent.key}", summary, link)
        reply = f"{result['summary']}\n\n[Open {title}]({link})"
    if run.input.get("conversation_id"):
        conversation_id = uuid.UUID(run.input["conversation_id"])
        db.add(Message(conversation_id=conversation_id, role="assistant", content=reply, agent_run_id=run.id))


async def _fail(db: AsyncSession, run_id: uuid.UUID, message: str) -> None:
    await db.rollback()
    run = await db.get_one(AgentRun, run_id, populate_existing=True)
    run.status, run.error, run.finished_at = "failed", message, datetime.now(UTC)
    await db.commit()


async def touch_conversation(db: AsyncSession, conversation: Conversation) -> None:
    conversation.updated_at = datetime.now(UTC)
    await db.flush()
