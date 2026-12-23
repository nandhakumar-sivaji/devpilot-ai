import uuid

from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.api.deps import CurrentIdentity, Db, Workspace, check_role, workspace_for
from app.core.errors import AppError, Conflict, Forbidden, NotFound
from app.models import Notification, Organization, OrganizationMember
from app.repositories import users as users_repo
from app.schemas.auth import MembershipOut
from app.schemas.workspace import MemberIn, MemberOut, MemberRoleIn, OrganizationIn, OrganizationOut
from app.services.logs import audit

router = APIRouter(prefix="/organizations", tags=["organizations"])


async def _workspace(db: Db, identity: CurrentIdentity, organization_id: uuid.UUID, role: str) -> Workspace:
    workspace = await workspace_for(db, identity.user, organization_id)
    check_role(workspace, role)
    return workspace


def _member_out(member: OrganizationMember) -> MemberOut:
    return MemberOut(
        user_id=member.user_id,
        full_name=member.user.full_name,
        email=member.user.email,
        role=member.role,
        joined_at=member.created_at,
    )


async def _member(db: Db, organization_id: uuid.UUID, user_id: uuid.UUID) -> OrganizationMember:
    member = await db.scalar(
        select(OrganizationMember)
        .options(joinedload(OrganizationMember.user))
        .where(OrganizationMember.organization_id == organization_id, OrganizationMember.user_id == user_id)
        .execution_options(populate_existing=True)
    )
    if member is None:
        raise NotFound("Member not found.")
    return member


async def _keep_an_owner(db: Db, member: OrganizationMember) -> None:
    if member.role != "owner":
        return
    # Locks the workspace, so two owners cannot remove each other at the same moment.
    await db.execute(
        select(Organization.id).where(Organization.id == member.organization_id).with_for_update()
    )
    owners = await db.scalar(
        select(func.count())
        .select_from(OrganizationMember)
        .where(
            OrganizationMember.organization_id == member.organization_id, OrganizationMember.role == "owner"
        )
    )
    if (owners or 0) <= 1:
        raise AppError("A workspace needs at least one owner.", code="last_owner")


@router.get("")
async def list_organizations(identity: CurrentIdentity, db: Db) -> list[MembershipOut]:
    rows = await users_repo.memberships(db, identity.user.id)
    return [MembershipOut(id=o.id, name=o.name, role=r, is_demo=o.is_demo) for o, r in rows]


@router.post("", status_code=201)
async def create_organization(data: OrganizationIn, identity: CurrentIdentity, db: Db) -> MembershipOut:
    organization = Organization(name=data.name)
    db.add(organization)
    await db.flush()
    db.add(OrganizationMember(organization_id=organization.id, user_id=identity.user.id, role="owner"))
    audit(db, "organization.created", user_id=identity.user.id, organization_id=organization.id)
    await db.commit()
    return MembershipOut(id=organization.id, name=organization.name, role="owner", is_demo=False)


@router.get("/{organization_id}")
async def get_organization(organization_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> OrganizationOut:
    workspace = await _workspace(db, identity, organization_id, "viewer")
    return OrganizationOut.model_validate(workspace.organization)


@router.patch("/{organization_id}")
async def rename_organization(
    organization_id: uuid.UUID, data: OrganizationIn, identity: CurrentIdentity, db: Db
) -> OrganizationOut:
    workspace = await _workspace(db, identity, organization_id, "admin")
    workspace.organization.name = data.name
    await db.commit()
    return OrganizationOut.model_validate(workspace.organization)


@router.get("/{organization_id}/members")
async def list_members(organization_id: uuid.UUID, identity: CurrentIdentity, db: Db) -> list[MemberOut]:
    await _workspace(db, identity, organization_id, "viewer")
    members = await db.scalars(
        select(OrganizationMember)
        .options(joinedload(OrganizationMember.user))
        .where(OrganizationMember.organization_id == organization_id)
        .order_by(OrganizationMember.created_at)
    )
    return [_member_out(m) for m in members]


@router.post("/{organization_id}/members", status_code=201)
async def add_member(
    organization_id: uuid.UUID, data: MemberIn, identity: CurrentIdentity, db: Db
) -> MemberOut:
    workspace = await _workspace(db, identity, organization_id, "admin")
    if data.role == "owner":
        check_role(workspace, "owner")
    user = await users_repo.by_email(db, data.email)
    if user is None:
        raise NotFound("No DevPilot AI account uses this email. Ask the person to create an account first.")
    db.add(OrganizationMember(organization_id=organization_id, user_id=user.id, role=data.role))
    db.add(
        Notification(
            organization_id=organization_id,
            user_id=user.id,
            title=f"You joined {workspace.organization.name}",
            body=f"{identity.user.full_name} added you as {data.role}.",
            link="/dashboard",
        )
    )
    audit(
        db,
        "organization.member_added",
        user_id=identity.user.id,
        organization_id=organization_id,
        member=str(user.id),
        role=data.role,
    )
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise Conflict("This person is already a member.") from exc
    return _member_out(await _member(db, organization_id, user.id))


@router.patch("/{organization_id}/members/{user_id}")
async def change_role(
    organization_id: uuid.UUID, user_id: uuid.UUID, data: MemberRoleIn, identity: CurrentIdentity, db: Db
) -> MemberOut:
    workspace = await _workspace(db, identity, organization_id, "admin")
    member = await _member(db, organization_id, user_id)
    if "owner" in (member.role, data.role):
        check_role(workspace, "owner")
    if data.role != "owner":
        await _keep_an_owner(db, member)
    member.role = data.role
    audit(
        db,
        "organization.role_changed",
        user_id=identity.user.id,
        organization_id=organization_id,
        member=str(user_id),
        role=data.role,
    )
    await db.commit()
    return _member_out(member)


@router.delete("/{organization_id}/members/{user_id}", status_code=204)
async def remove_member(
    organization_id: uuid.UUID, user_id: uuid.UUID, identity: CurrentIdentity, db: Db
) -> None:
    workspace = await _workspace(db, identity, organization_id, "viewer")
    if user_id != identity.user.id:  # Anyone may leave; removing others needs a role.
        check_role(workspace, "admin")
    member = await _member(db, organization_id, user_id)
    if member.role == "owner" and workspace.role != "owner":
        raise Forbidden("Only an owner can remove another owner.")
    await _keep_an_owner(db, member)
    await db.delete(member)
    audit(
        db,
        "organization.member_removed",
        user_id=identity.user.id,
        organization_id=organization_id,
        member=str(user_id),
    )
    await db.commit()
