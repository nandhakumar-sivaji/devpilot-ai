"""Agent status, run history and token usage."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query
from pydantic import Field
from sqlalchemy import Date, cast, func, select

from app.agents.registry import AGENTS
from app.api.deps import Db, Member, Viewer
from app.core.config import get_settings
from app.core.errors import Conflict, NotFound
from app.models import AgentRun, Conversation, UsageRecord
from app.repositories import tenant
from app.schemas.agents import AgentInfo, AgentsOut, UsageByAgent, UsageDay, UsageOut
from app.schemas.common import Page, PageParams
from app.schemas.workspace import AgentRunDetail, AgentRunOut
from app.services import runs

router = APIRouter()


@router.get("/agents", tags=["agents"])
async def list_agents(ws: Viewer, db: Db) -> AgentsOut:
    settings = get_settings()
    configured = settings.openai_api_key is not None
    return AgentsOut(
        configured=configured,
        worker_online=await runs.worker_online(),
        model=settings.openai_model if configured else None,
        runs_today=await runs.runs_today(db, ws.org_id),
        daily_limit=settings.ai_daily_run_limit,
        agents=[
            AgentInfo(
                key=a.key,
                name=a.name,
                description=a.description,
                path=a.path,
                page=a.page,
                uses_repository_tools=a.uses_tools,
                result_schema=a.result.model_json_schema(),
            )
            for a in AGENTS.values()
        ],
    )


class RunQuery(PageParams):
    agent: str | None = Field(None, max_length=32)
    status: Literal["queued", "running", "succeeded", "failed"] | None = None


@router.get("/agents/runs", tags=["agents"])
async def list_runs(query: Annotated[RunQuery, Query()], ws: Viewer, db: Db) -> Page[AgentRunOut]:
    await runs.expire_stale(db, ws.org_id)
    filters = []
    if query.agent:
        filters.append(AgentRun.agent == query.agent)
    if query.status:
        filters.append(AgentRun.status == query.status)
    rows, total = await tenant.paginate(db, AgentRun, ws.org_id, query, *filters)
    items = [AgentRunOut.model_validate(r) for r in rows]
    return Page(items=items, total=total, page=query.page, page_size=query.page_size)


async def result_link(db: Db, run: AgentRun) -> str | None:
    # A chat run can belong to any agent, so the other tables are checked too.
    for agent in [AGENTS[run.agent]] if run.agent in AGENTS else AGENTS.values():
        model: Any = agent.model
        found = await db.scalar(select(model.id).where(model.agent_run_id == run.id))
        if found:
            return f"{agent.page}/{found}"
    return None


@router.get("/agents/runs/{run_id}", tags=["agents"])
async def get_run(run_id: uuid.UUID, ws: Viewer, db: Db) -> AgentRunDetail:
    await runs.expire_stale(db, ws.org_id)
    run = await tenant.fetch(db, AgentRun, ws.org_id, run_id, "Agent run")
    detail = AgentRunDetail.model_validate(run)
    if run.status == "succeeded":
        detail.link = await result_link(db, run)
    return detail


@router.post("/agents/runs/{run_id}/retry", status_code=202, tags=["agents"])
async def retry_run(run_id: uuid.UUID, ws: Member, db: Db) -> AgentRunOut:
    """Starts a new run with the input of a failed one."""
    old = await tenant.fetch(db, AgentRun, ws.org_id, run_id, "Agent run")
    if old.input.get("conversation_id"):
        # Conversations are private to the person who started them.
        conversation = await db.get(Conversation, uuid.UUID(old.input["conversation_id"]))
        if conversation is None or conversation.user_id != ws.user.id:
            raise NotFound("Agent run not found.")
    if old.status != "failed":
        raise Conflict("Only a failed run can be started again.")
    await runs.ensure_ready()
    run = await runs.create(db, ws.org_id, ws.user.id, old.agent, old.input, old.title, old.project_id)
    await db.commit()
    await runs.dispatch(db, run)
    return AgentRunOut.model_validate(run)


@router.get("/usage", tags=["usage"])
async def usage(ws: Viewer, db: Db, days: Annotated[int, Query(ge=1, le=90)] = 30) -> UsageOut:
    first = datetime.now(UTC).date() - timedelta(days=days - 1)
    day = cast(func.timezone("UTC", UsageRecord.created_at), Date)
    where = [UsageRecord.organization_id == ws.org_id, day >= first]
    sent, received = func.sum(UsageRecord.input_tokens), func.sum(UsageRecord.output_tokens)
    by_agent = await db.execute(
        select(UsageRecord.agent, UsageRecord.model, func.count(), sent, received)
        .where(*where)
        .group_by(UsageRecord.agent, UsageRecord.model)
        .order_by((sent + received).desc())
    )
    agents = [UsageByAgent(agent=a, model=m, calls=n, input_tokens=i, output_tokens=o) for a, m, n, i, o in by_agent]
    found = {d: (i, o) for d, i, o in await db.execute(select(day, sent, received).where(*where).group_by(day))}
    every = [first + timedelta(days=n) for n in range(days)]
    return UsageOut(
        days=days,
        calls=sum(a.calls for a in agents),
        input_tokens=sum(a.input_tokens for a in agents),
        output_tokens=sum(a.output_tokens for a in agents),
        runs_today=await runs.runs_today(db, ws.org_id),
        daily_limit=get_settings().ai_daily_run_limit,
        by_agent=agents,
        per_day=[
            UsageDay(day=d.isoformat(), input_tokens=found.get(d, (0, 0))[0], output_tokens=found.get(d, (0, 0))[1])
            for d in every
        ],
    )
