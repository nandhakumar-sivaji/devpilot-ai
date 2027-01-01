"""The same five endpoints for each of the six specialised agents."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Query
from pydantic import Field, ValidationError

from app.agents import diagrams
from app.agents.registry import AGENTS, Agent
from app.agents.schemas import ArchitectureResult
from app.api.deps import Db, Member, Viewer, Workspace, check_role
from app.core.errors import AppError
from app.models import Project, Repository
from app.repositories import tenant
from app.schemas.agents import ArtifactOut, ArtifactPatch, ArtifactRow
from app.schemas.common import Page, PageParams
from app.schemas.workspace import AgentRunOut
from app.services import runs
from app.services.logs import activity

MAX_RESULT_TEXT = 400_000


class ArtifactQuery(PageParams):
    q: str = Field("", max_length=100)
    project_id: uuid.UUID | None = None


def first_line(data: Any, name: str) -> str:
    """A title for the run until the agent has written a better one."""
    for field in ("description", "error_message", "filename", "stack_trace", "logs", "log"):
        text = getattr(data, field, "")
        if text:
            return text.strip().splitlines()[0][:120]
    paths = getattr(data, "paths", None)
    return paths[0] if paths else name


def present(agent: Agent, row: Any) -> ArtifactOut:
    out = ArtifactOut.model_validate(row)
    if agent.key == "architecture" and row.result:
        result = ArchitectureResult.model_validate(row.result)
        drawn = {"architecture": diagrams.architecture(result), "database": diagrams.database(result)}
        out.diagrams = {name: text for name, text in drawn.items() if text}
    return out


async def check_links(db: Db, ws: Workspace, data: Any) -> None:
    if data.project_id:
        await tenant.fetch(db, Project, ws.org_id, data.project_id, "Project")
    if getattr(data, "repository_id", None):
        row = await tenant.fetch(db, Repository, ws.org_id, data.repository_id, "Repository")
        if row.is_sample:
            raise AppError("This is a sample repository record, so it has no files.", status=409, code="sample")


def build(agent: Agent) -> APIRouter:
    router = APIRouter(prefix=f"/{agent.path}", tags=[agent.path])
    model, label = agent.model, agent.name
    input_type: Any = agent.input

    async def start(data: input_type, ws: Member, db: Db) -> AgentRunOut:
        await runs.ensure_ready()
        await check_links(db, ws, data)
        values = data.model_dump(mode="json", exclude={"project_id"})
        title = first_line(data, label)
        run = await runs.create(db, ws.org_id, ws.user.id, agent.key, values, title, data.project_id)
        await db.commit()
        await runs.dispatch(db, run)
        return AgentRunOut.model_validate(run)

    async def list_results(query: Annotated[ArtifactQuery, Query()], ws: Viewer, db: Db) -> Page[ArtifactRow]:
        filters = []
        if query.q:
            filters.append(tenant.contains(model.title, query.q))
        if query.project_id:
            filters.append(model.project_id == query.project_id)
        rows, total = await tenant.paginate(db, model, ws.org_id, query, *filters)
        items = [ArtifactRow.model_validate(r) for r in rows]
        return Page(items=items, total=total, page=query.page, page_size=query.page_size)

    async def get_result(item_id: uuid.UUID, ws: Viewer, db: Db) -> ArtifactOut:
        return present(agent, await tenant.fetch(db, model, ws.org_id, item_id, "Result"))

    async def update_result(item_id: uuid.UUID, data: ArtifactPatch, ws: Member, db: Db) -> ArtifactOut:
        row: Any = await tenant.fetch(db, model, ws.org_id, item_id, "Result")
        if data.result is not None:
            try:
                result = agent.result.model_validate(data.result)
            except ValidationError as exc:
                place = ".".join(str(p) for p in exc.errors()[0]["loc"])
                raise AppError(
                    f"The result is not complete. Check {place}.", status=422, code="invalid_result"
                ) from exc
            saved = result.model_dump(mode="json")
            if len(str(saved)) > MAX_RESULT_TEXT:
                raise AppError("The result is too long to save.", status=422, code="invalid_result")
            row.result = saved
            row.title = saved["title"].strip()[:200] or row.title
        if data.title:
            row.title = data.title
            row.result = {**row.result, "title": data.title}
        activity(db, ws.org_id, ws.user.id, "result.updated", f"Edited {row.title}", f"{agent.page}/{row.id}")
        await db.commit()
        return present(agent, row)

    async def delete_result(item_id: uuid.UUID, ws: Member, db: Db) -> None:
        row: Any = await tenant.fetch(db, model, ws.org_id, item_id, "Result")
        if row.created_by != ws.user.id:
            check_role(ws, "admin")
        activity(db, ws.org_id, ws.user.id, "result.deleted", f"Deleted {row.title}")
        await db.delete(row)
        await db.commit()

    name = agent.key
    router.add_api_route(
        "", start, methods=["POST"], status_code=202, name=f"start_{name}", description=agent.description
    )
    router.add_api_route("", list_results, methods=["GET"], name=f"list_{name}")
    router.add_api_route("/{item_id}", get_result, methods=["GET"], name=f"get_{name}")
    router.add_api_route("/{item_id}", update_result, methods=["PATCH"], name=f"update_{name}")
    router.add_api_route("/{item_id}", delete_result, methods=["DELETE"], status_code=204, name=f"delete_{name}")
    return router


router = APIRouter()
for _agent in AGENTS.values():
    router.include_router(build(_agent))
