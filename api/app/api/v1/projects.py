import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import Field
from sqlalchemy import ColumnElement

from app.api.deps import Admin, Db, Member, Viewer
from app.models import Project
from app.repositories import tenant
from app.schemas.common import Page, PageParams
from app.schemas.workspace import ProjectIn, ProjectOut, ProjectPatch
from app.services.logs import activity, audit

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectQuery(PageParams):
    q: str = Field("", max_length=100)
    status: Literal["active", "archived"] | None = None


@router.get("")
async def list_projects(query: Annotated[ProjectQuery, Query()], ws: Viewer, db: Db) -> Page[ProjectOut]:
    filters: list[ColumnElement[bool]] = []
    if query.q:
        filters.append(tenant.contains(Project.name, query.q) | tenant.contains(Project.description, query.q))
    if query.status:
        filters.append(Project.status == query.status)
    rows, total = await tenant.paginate(db, Project, ws.org_id, query, *filters, order=Project.updated_at.desc())
    items = [ProjectOut.model_validate(r) for r in rows]
    return Page(items=items, total=total, page=query.page, page_size=query.page_size)


@router.post("", status_code=201)
async def create_project(data: ProjectIn, ws: Member, db: Db) -> ProjectOut:
    project = Project(organization_id=ws.org_id, created_by=ws.user.id, **data.model_dump())
    db.add(project)
    await db.flush()
    link = f"/dashboard/projects/{project.id}"
    activity(db, ws.org_id, ws.user.id, "project.created", f"Created project {project.name}", link)
    await db.commit()
    return ProjectOut.model_validate(project)


@router.get("/{project_id}")
async def get_project(project_id: uuid.UUID, ws: Viewer, db: Db) -> ProjectOut:
    return ProjectOut.model_validate(await tenant.fetch(db, Project, ws.org_id, project_id, "Project"))


@router.patch("/{project_id}")
async def update_project(project_id: uuid.UUID, data: ProjectPatch, ws: Member, db: Db) -> ProjectOut:
    project = await tenant.fetch(db, Project, ws.org_id, project_id, "Project")
    before = project.status
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(project, field, value)
    verb = "Updated"
    if project.status != before:
        verb = "Archived" if project.status == "archived" else "Restored"
    link = f"/dashboard/projects/{project.id}"
    activity(db, ws.org_id, ws.user.id, "project.updated", f"{verb} project {project.name}", link)
    await db.commit()
    return ProjectOut.model_validate(project)


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: uuid.UUID, ws: Admin, db: Db) -> None:
    project = await tenant.fetch(db, Project, ws.org_id, project_id, "Project")
    activity(db, ws.org_id, ws.user.id, "project.deleted", f"Deleted project {project.name}")
    audit(db, "project.deleted", user_id=ws.user.id, organization_id=ws.org_id, project=str(project_id))
    await db.delete(project)
    await db.commit()
