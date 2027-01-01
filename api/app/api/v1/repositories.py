import uuid
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import Field
from sqlalchemy.exc import IntegrityError

from app.agents.schemas import Ref
from app.api.deps import Admin, Db, Member, Viewer, Workspace
from app.core.errors import AppError, Conflict
from app.core.rate_limit import enforce
from app.integrations.github import GitHubError, GitHubRepository
from app.models import Project, Repository
from app.repositories import tenant
from app.schemas.common import Page, PageParams
from app.schemas.workspace import (
    RepositoryFiles,
    RepositoryIn,
    RepositoryOut,
    RepositoryPatch,
    RepositoryStatus,
)
from app.services.logs import activity

router = APIRouter(prefix="/repositories", tags=["repositories"])


class RepositoryQuery(PageParams):
    q: str = Field("", max_length=100)
    project_id: uuid.UUID | None = None


@router.get("")
async def list_repositories(query: Annotated[RepositoryQuery, Query()], ws: Viewer, db: Db) -> Page[RepositoryOut]:
    filters = []
    if query.q:
        filters.append(tenant.contains(Repository.full_name, query.q))
    if query.project_id:
        filters.append(Repository.project_id == query.project_id)
    rows, total = await tenant.paginate(db, Repository, ws.org_id, query, *filters)
    items = [RepositoryOut.model_validate(r) for r in rows]
    return Page(items=items, total=total, page=query.page, page_size=query.page_size)


@router.post("", status_code=201)
async def add_repository(data: RepositoryIn, ws: Member, db: Db) -> RepositoryOut:
    if data.project_id:
        await tenant.fetch(db, Project, ws.org_id, data.project_id, "Project")
    row = Repository(organization_id=ws.org_id, created_by=ws.user.id, **data.model_dump())
    db.add(row)
    summary = f"Added repository {data.full_name}"
    activity(db, ws.org_id, ws.user.id, "repository.added", summary, "/dashboard/repositories")
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise Conflict("This repository is already in the workspace.") from exc
    return RepositoryOut.model_validate(row)


@router.get("/{repository_id}")
async def get_repository(repository_id: uuid.UUID, ws: Viewer, db: Db) -> RepositoryOut:
    row = await tenant.fetch(db, Repository, ws.org_id, repository_id, "Repository")
    return RepositoryOut.model_validate(row)


@router.patch("/{repository_id}")
async def update_repository(repository_id: uuid.UUID, data: RepositoryPatch, ws: Member, db: Db) -> RepositoryOut:
    row = await tenant.fetch(db, Repository, ws.org_id, repository_id, "Repository")
    if data.default_branch:
        row.default_branch = data.default_branch
    if "project_id" in data.model_fields_set:
        if data.project_id:
            await tenant.fetch(db, Project, ws.org_id, data.project_id, "Project")
        row.project_id = data.project_id
    await db.commit()
    return RepositoryOut.model_validate(row)


@router.delete("/{repository_id}", status_code=204)
async def remove_repository(repository_id: uuid.UUID, ws: Admin, db: Db) -> None:
    row = await tenant.fetch(db, Repository, ws.org_id, repository_id, "Repository")
    activity(db, ws.org_id, ws.user.id, "repository.removed", f"Removed repository {row.full_name}")
    await db.delete(row)
    await db.commit()


async def github(repository_id: uuid.UUID, ws: Workspace, db: Db) -> GitHubRepository:
    row = await tenant.fetch(db, Repository, ws.org_id, repository_id, "Repository")
    if row.is_sample:
        raise AppError("This is a sample record. It has no repository on GitHub.", status=409, code="sample")
    await enforce("github", str(ws.user.id), limit=60, window=3600)
    return GitHubRepository(row.full_name, row.default_branch, ws.org_id)


@router.get("/{repository_id}/status")
async def repository_status(repository_id: uuid.UUID, ws: Viewer, db: Db) -> RepositoryStatus:
    """Checks on GitHub whether DevPilot AI can read the repository."""
    async with await github(repository_id, ws, db) as repo:
        try:
            return RepositoryStatus.model_validate(await repo.info())
        except GitHubError as exc:
            raise AppError(str(exc), status=502, code="github_error") from exc


@router.get("/{repository_id}/files")
async def repository_files(
    repository_id: uuid.UUID, ws: Viewer, db: Db, ref: Annotated[Ref, Query()] = ""
) -> RepositoryFiles:
    async with await github(repository_id, ws, db) as repo:
        try:
            return RepositoryFiles.model_validate(await repo.files(ref=ref))
        except GitHubError as exc:
            raise AppError(str(exc), status=502, code="github_error") from exc
