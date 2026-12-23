import uuid
from datetime import datetime

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuthSession, EmailToken, Organization, OrganizationMember, User


async def by_email(db: AsyncSession, email: str) -> User | None:
    return await db.scalar(select(User).where(User.email == email.lower()))


async def active_session(
    db: AsyncSession, user_id: uuid.UUID, session_id: uuid.UUID, now: datetime
) -> tuple[User, AuthSession] | None:
    row = (
        await db.execute(
            select(User, AuthSession)
            .join(AuthSession, AuthSession.user_id == User.id)
            .where(
                User.id == user_id,
                User.is_active,
                AuthSession.id == session_id,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > now,
            )
        )
    ).first()
    return (row[0], row[1]) if row else None


async def session_by_refresh_hash(db: AsyncSession, token_hash: str) -> AuthSession | None:
    """Locks the row, so two refreshes at the same moment run one after the other."""
    return await db.scalar(
        select(AuthSession)
        .where(or_(AuthSession.token_hash == token_hash, AuthSession.previous_token_hash == token_hash))
        .with_for_update()
    )


async def revoke_sessions(
    db: AsyncSession, user_id: uuid.UUID, now: datetime, *, keep: uuid.UUID | None = None
) -> None:
    statement = update(AuthSession).where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
    if keep:
        statement = statement.where(AuthSession.id != keep)
    await db.execute(statement.values(revoked_at=now))


async def usable_email_token(
    db: AsyncSession, purpose: str, token_hash: str, now: datetime
) -> EmailToken | None:
    return await db.scalar(
        select(EmailToken)
        .where(
            EmailToken.purpose == purpose,
            EmailToken.token_hash == token_hash,
            EmailToken.used_at.is_(None),
            EmailToken.expires_at > now,
        )
        .with_for_update()
    )


async def cancel_email_tokens(db: AsyncSession, user_id: uuid.UUID, purpose: str, now: datetime) -> None:
    await db.execute(
        update(EmailToken)
        .where(EmailToken.user_id == user_id, EmailToken.purpose == purpose, EmailToken.used_at.is_(None))
        .values(used_at=now)
    )


async def memberships(db: AsyncSession, user_id: uuid.UUID) -> list[tuple[Organization, str]]:
    rows = await db.execute(
        select(Organization, OrganizationMember.role)
        .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
        .where(OrganizationMember.user_id == user_id)
        .order_by(OrganizationMember.created_at, Organization.id)
    )
    return [(org, role) for org, role in rows]
