import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ActivityLog, AuditLog


def audit(
    db: AsyncSession,
    event: str,
    *,
    user_id: uuid.UUID | None = None,
    organization_id: uuid.UUID | None = None,
    ip: str | None = None,
    **details: str,
) -> None:
    db.add(
        AuditLog(event=event, user_id=user_id, organization_id=organization_id, ip_address=ip, details=details)
    )


def activity(
    db: AsyncSession,
    organization_id: uuid.UUID,
    user_id: uuid.UUID | None,
    action: str,
    summary: str,
    link: str | None = None,
) -> None:
    db.add(
        ActivityLog(
            organization_id=organization_id, user_id=user_id, action=action, summary=summary[:300], link=link
        )
    )
