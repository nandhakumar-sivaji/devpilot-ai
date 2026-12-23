"""Creates the local demo account and synthetic sample data. Run with: python -m app.seed"""

import asyncio
import sys
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import get_engine, get_sessionmaker
from app.models import (
    ActivityLog,
    Notification,
    Organization,
    OrganizationMember,
    Project,
    Repository,
    User,
)

SAMPLE_PROJECTS = [
    ("Customer portal", "Sample project. Lets customers track orders and support requests.", "Next.js, FastAPI"),
    ("Inventory service", "Sample project. Keeps stock levels in step across warehouses.", "Python, PostgreSQL"),
    ("Mobile checkout", "Sample project. A shorter checkout for small screens.", "React Native, Node.js"),
]


async def seed(db: AsyncSession) -> bool:
    """Returns False when the demo account already exists."""
    settings = get_settings()
    if settings.is_production:
        raise RuntimeError("Seeding is for local development. ENVIRONMENT is production.")
    if settings.demo_user_password is None:
        raise RuntimeError("Set DEMO_USER_PASSWORD in backend/.env before seeding.")
    email = settings.demo_user_email.lower()
    if await db.scalar(select(User.id).where(User.email == email)):
        return False

    now = datetime.now(UTC)
    user = User(
        email=email,
        full_name="Demo Developer",
        password_hash=hash_password(settings.demo_user_password.get_secret_value()),
        email_verified_at=now,
    )
    organization = Organization(name="Demo Studio", is_demo=True)
    db.add_all([user, organization])
    await db.flush()
    db.add(OrganizationMember(organization_id=organization.id, user_id=user.id, role="owner"))
    for index, (name, description, stack) in enumerate(SAMPLE_PROJECTS):
        when = now - timedelta(days=index * 2, hours=index + 1)
        project = Project(
            organization_id=organization.id,
            created_by=user.id,
            name=name,
            description=description,
            tech_stack=stack,
            is_sample=True,
            created_at=when,
            updated_at=when,
        )
        db.add(project)
        await db.flush()
        db.add(
            ActivityLog(
                organization_id=organization.id,
                user_id=user.id,
                action="project.created",
                summary=f"Created project {name}",
                link=f"/dashboard/projects/{project.id}",
                is_sample=True,
                created_at=when,
            )
        )
        if index == 0:
            db.add(
                Repository(
                    organization_id=organization.id,
                    project_id=project.id,
                    created_by=user.id,
                    full_name="demo-studio/customer-portal",
                    is_sample=True,
                )
            )
    db.add(
        Notification(
            organization_id=organization.id,
            user_id=user.id,
            title="Welcome to DevPilot AI",
            body="This workspace holds sample projects, marked Sample. Your own work appears next to them.",
            link="/dashboard/projects",
        )
    )
    await db.commit()
    return True


async def main() -> int:
    try:
        async with get_sessionmaker()() as db:
            created = await seed(db)
    except RuntimeError as exc:
        print(f"Seeding refused: {exc}", file=sys.stderr)
        return 1
    finally:
        await get_engine().dispose()
    print("Demo account and sample data created." if created else "Demo account already exists. Nothing changed.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
