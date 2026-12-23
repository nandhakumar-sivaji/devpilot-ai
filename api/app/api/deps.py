"""Request dependencies: who is calling, from which workspace, and with which role."""

import uuid
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import Cookie, Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.config import get_settings
from app.core.errors import Forbidden, NotFound, Unauthorized
from app.database.session import get_db
from app.models import AuthSession, Organization, OrganizationMember, User
from app.models.workspace import ROLES
from app.repositories import users as repo

Db = Annotated[AsyncSession, Depends(get_db)]

ACCESS_COOKIE = "dp_access"
REFRESH_COOKIE = "dp_refresh"
CSRF_COOKIE = "dp_csrf"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def client_ip(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and peer in get_settings().trusted_proxy_set:
        # The last entry was added by our own proxy. Earlier ones come from the caller.
        return forwarded.split(",")[-1].strip()[:64]
    return peer


ClientIp = Annotated[str, Depends(client_ip)]


@dataclass
class Identity:
    user: User
    session: AuthSession


async def get_identity(
    request: Request,
    db: Db,
    token: Annotated[str | None, Cookie(alias=ACCESS_COOKIE, include_in_schema=False)] = None,
    csrf: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> Identity:
    decoded = security.decode_access_token(token) if token else None
    row = await repo.active_session(db, *decoded, datetime.now(UTC)) if decoded else None
    if row is None:
        raise Unauthorized("Sign in to continue.")
    if request.method not in SAFE_METHODS and not security.csrf_matches(row[1].id, csrf):
        raise Forbidden("The request could not be verified. Reload the page.", code="csrf_failed")
    return Identity(*row)


CurrentIdentity = Annotated[Identity, Depends(get_identity)]


@dataclass
class Workspace:
    user: User
    organization: Organization
    role: str

    @property
    def org_id(self) -> uuid.UUID:
        return self.organization.id


async def workspace_for(db: AsyncSession, user: User, organization_id: uuid.UUID | None) -> Workspace:
    query = (
        select(Organization, OrganizationMember.role)
        .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
        .where(OrganizationMember.user_id == user.id)
        .order_by(OrganizationMember.created_at, Organization.id)
        .limit(1)
    )
    if organization_id:
        query = query.where(Organization.id == organization_id)
    row = (await db.execute(query)).first()
    if row is None:
        # The same answer whether or not the workspace exists.
        raise NotFound("Workspace not found.", code="workspace_not_found")
    return Workspace(user, row[0], row[1])


def check_role(workspace: Workspace, role: str) -> None:
    if ROLES.index(workspace.role) < ROLES.index(role):
        raise Forbidden(f"This action needs the {role} role or higher in this workspace.")


def require(role: str) -> Callable[..., Coroutine[Any, Any, Workspace]]:
    """The workspace in X-Organization-Id (or the user's first one), if they hold at least this role."""

    async def dependency(
        identity: CurrentIdentity,
        db: Db,
        organization_id: Annotated[uuid.UUID | None, Header(alias="X-Organization-Id")] = None,
    ) -> Workspace:
        workspace = await workspace_for(db, identity.user, organization_id)
        check_role(workspace, role)
        return workspace

    return dependency


Viewer = Annotated[Workspace, Depends(require("viewer"))]
Member = Annotated[Workspace, Depends(require("member"))]
Admin = Annotated[Workspace, Depends(require("admin"))]
