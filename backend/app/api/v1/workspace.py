"""Dashboard overview, search, notifications and agent history."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query
from pydantic import Field
from sqlalchemy import Date, cast, func, select, update

from app.api.deps import Db, Viewer
from app.models import (
    ActivityLog,
    AgentRun,
    ArchitectureDesign,
    BugReport,
    CodeReview,
    DevopsAnalysis,
    Notification,
    Project,
    Repository,
    Requirement,
    TestGeneration,
)
from app.repositories import tenant
from app.schemas.common import Page, PageParams
from app.schemas.workspace import (
    ActivityOut,
    AgentRunDetail,
    AgentRunOut,
    DayCount,
    NotificationOut,
    OverviewOut,
    ProjectOut,
    SearchHit,
    StatsOut,
)

router = APIRouter()


@router.get("/dashboard/overview", tags=["dashboard"])
async def overview(ws: Viewer, db: Db) -> OverviewOut:
    counted: dict[str, tuple[Any, list[Any]]] = {
        "projects": (Project, [Project.status == "active"]),
        "requirements": (Requirement, []),
        "code_reviews": (CodeReview, []),
        "tests": (TestGeneration, []),
    }
    stats: dict[str, int] = {}
    for name, (model, filters) in counted.items():
        stats[name] = await tenant.count(db, model, ws.org_id, *filters)
        stats[f"sample_{name}"] = await tenant.count(db, model, ws.org_id, model.is_sample, *filters)

    active = Project.status == "active"
    projects, _ = await tenant.paginate(
        db, Project, ws.org_id, PageParams(page=1, page_size=5), active, order=Project.updated_at.desc()
    )
    activity, _ = await tenant.paginate(db, ActivityLog, ws.org_id, PageParams(page=1, page_size=8))
    runs, _ = await tenant.paginate(db, AgentRun, ws.org_id, PageParams(page=1, page_size=5))

    first = datetime.now(UTC).date() - timedelta(days=13)
    day = cast(func.timezone("UTC", AgentRun.created_at), Date)
    rows = await db.execute(
        select(day, func.count()).where(AgentRun.organization_id == ws.org_id, day >= first).group_by(day)
    )
    by_day = {d: n for d, n in rows}
    days = [first + timedelta(days=i) for i in range(14)]
    return OverviewOut(
        stats=StatsOut(**stats),
        activity=[ActivityOut.model_validate(a) for a in activity],
        projects=[ProjectOut.model_validate(p) for p in projects],
        runs=[AgentRunOut.model_validate(r) for r in runs],
        runs_per_day=[DayCount(day=d.isoformat(), runs=by_day.get(d, 0)) for d in days],
    )


SEARCHABLE: list[tuple[str, Any, str, str]] = [
    ("Project", Project, "name", "/dashboard/projects/{id}"),
    ("Repository", Repository, "full_name", "/dashboard/repositories"),
    ("Requirements", Requirement, "title", "/dashboard/requirements/{id}"),
    ("Architecture", ArchitectureDesign, "title", "/dashboard/architecture/{id}"),
    ("Code review", CodeReview, "title", "/dashboard/code-review/{id}"),
    ("Tests", TestGeneration, "title", "/dashboard/testing/{id}"),
    ("Bug", BugReport, "title", "/dashboard/bugs/{id}"),
    ("DevOps", DevopsAnalysis, "title", "/dashboard/devops/{id}"),
]


@router.get("/search", tags=["dashboard"])
async def search(q: Annotated[str, Query(min_length=2, max_length=100)], ws: Viewer, db: Db) -> list[SearchHit]:
    hits: list[SearchHit] = []
    for kind, model, column_name, link in SEARCHABLE:
        column = getattr(model, column_name)
        rows = await db.execute(
            select(model.id, column)
            .where(model.organization_id == ws.org_id, tenant.contains(column, q.strip()))
            .order_by(model.updated_at.desc())
            .limit(5)
        )
        hits += [SearchHit(kind=kind, id=i, title=t, link=link.format(id=i)) for i, t in rows]
    return hits


@router.get("/activity", tags=["dashboard"])
async def list_activity(page: Annotated[PageParams, Query()], ws: Viewer, db: Db) -> Page[ActivityOut]:
    rows, total = await tenant.paginate(db, ActivityLog, ws.org_id, page)
    items = [ActivityOut.model_validate(r) for r in rows]
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


@router.get("/notifications", tags=["notifications"])
async def list_notifications(
    page: Annotated[PageParams, Query()], ws: Viewer, db: Db
) -> Page[NotificationOut]:
    mine = Notification.user_id == ws.user.id
    rows, total = await tenant.paginate(db, Notification, ws.org_id, page, mine)
    items = [NotificationOut.model_validate(r) for r in rows]
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


@router.post("/notifications/read", status_code=204, tags=["notifications"])
async def mark_notifications_read(ws: Viewer, db: Db) -> None:
    await db.execute(
        update(Notification)
        .where(
            Notification.organization_id == ws.org_id,
            Notification.user_id == ws.user.id,
            Notification.read_at.is_(None),
        )
        .values(read_at=func.now())
    )
    await db.commit()


class RunQuery(PageParams):
    agent: str | None = Field(None, max_length=32)
    status: Literal["queued", "running", "succeeded", "failed"] | None = None


@router.get("/agents/runs", tags=["agents"])
async def list_runs(query: Annotated[RunQuery, Query()], ws: Viewer, db: Db) -> Page[AgentRunOut]:
    filters = []
    if query.agent:
        filters.append(AgentRun.agent == query.agent)
    if query.status:
        filters.append(AgentRun.status == query.status)
    rows, total = await tenant.paginate(db, AgentRun, ws.org_id, query, *filters)
    items = [AgentRunOut.model_validate(r) for r in rows]
    return Page(items=items, total=total, page=query.page, page_size=query.page_size)


@router.get("/agents/runs/{run_id}", tags=["agents"])
async def get_run(run_id: uuid.UUID, ws: Viewer, db: Db) -> AgentRunDetail:
    return AgentRunDetail.model_validate(await tenant.fetch(db, AgentRun, ws.org_id, run_id, "Agent run"))
