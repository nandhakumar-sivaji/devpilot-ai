"""Creates the local demo account and synthetic sample data. Run with: python -m app.seed"""

import asyncio
import sys
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.schemas import CodeReviewResult, RequirementsResult
from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import get_engine, get_sessionmaker
from app.models import (
    ActivityLog,
    CodeReview,
    Notification,
    Organization,
    OrganizationMember,
    Project,
    Repository,
    Requirement,
    User,
)

SAMPLE_PROJECTS = [
    (
        "Customer portal",
        "Sample project. Lets customers track orders and support requests.",
        "Next.js, FastAPI",
    ),
    (
        "Inventory service",
        "Sample project. Keeps stock levels in step across warehouses.",
        "Python, PostgreSQL",
    ),
    ("Mobile checkout", "Sample project. A shorter checkout for small screens.", "React Native, Node.js"),
]


SAMPLE_NOTE = "This sample was written by hand to show the layout. No AI model produced it."

SAMPLE_REQUIREMENTS = {
    "title": "Order tracking (sample)",
    "summary": f"{SAMPLE_NOTE} Customers follow an order from payment to delivery without calling support.",
    "functional_requirements": [
        {
            "title": "Order status",
            "description": "A signed-in customer sees the status of each of their orders.",
            "priority": "must",
        },
        {
            "title": "Delivery message",
            "description": "The customer gets an email when an order leaves the warehouse.",
            "priority": "should",
        },
    ],
    "non_functional_requirements": [
        {"category": "Security", "description": "Customers can open only their own orders."},
        {"category": "Performance", "description": "The order list opens within two seconds."},
    ],
    "user_stories": [
        {
            "role": "customer",
            "goal": "see where my order is",
            "benefit": "I know when to be at home",
            "acceptance_criteria": [
                "The page shows the current status and the time of the last change.",
                "Another customer's order number gives the answer Not found.",
            ],
        }
    ],
    "acceptance_criteria": ["Every status change appears on the page within one minute."],
    "technical_recommendations": [
        {"title": "Store each status change", "reason": "The history answers most support questions."}
    ],
    "development_tasks": [
        {"title": "Add the status history table", "description": "With order, status and time.", "size": "small"},
        {"title": "Build the order page", "description": "List, detail and empty state.", "size": "medium"},
    ],
    "open_questions": ["How long should finished orders stay visible?"],
}

SAMPLE_CODE = """def add_stock(stock, item, amount):
    stock[item] = stock[item] + amount
    return stock
"""

SAMPLE_REVIEW = {
    "title": "Stock update (sample)",
    "summary": f"{SAMPLE_NOTE} The function fails for an item that is not in stock yet.",
    "findings": [
        {
            "title": "Unknown items raise an error",
            "category": "bug",
            "severity": "medium",
            "file": "stock.py",
            "start_line": 2,
            "end_line": 2,
            "explanation": "stock[item] raises KeyError when the item is new.",
            "recommendation": "Start from zero for items that are not in the dictionary.",
            "suggested_patch": "    stock[item] = stock.get(item, 0) + amount",
        }
    ],
    "not_checked": ["Whether several requests can change the same stock at once."],
}


async def add_sample_results(db: AsyncSession, organization_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """Adds one sample requirement and one sample review, unless the workspace already has them."""
    if await db.scalar(
        select(Requirement.id).where(Requirement.organization_id == organization_id, Requirement.is_sample).limit(1)
    ):
        return False
    project_id = await db.scalar(
        select(Project.id)
        .where(Project.organization_id == organization_id, Project.is_sample)
        .order_by(Project.created_at.desc())
        .limit(1)
    )
    shared = {
        "organization_id": organization_id,
        "project_id": project_id,
        "created_by": user_id,
        "is_sample": True,
    }
    requirement = RequirementsResult.model_validate(SAMPLE_REQUIREMENTS)
    review = CodeReviewResult.model_validate(SAMPLE_REVIEW)
    db.add_all(
        [
            Requirement(
                title=requirement.title,
                input={"description": "Customers should see where their order is."},
                result=requirement.model_dump(mode="json"),
                **shared,
            ),
            CodeReview(
                title=review.title,
                input={"code": SAMPLE_CODE, "filename": "stock.py"},
                result=review.model_dump(mode="json"),
                **shared,
            ),
        ]
    )
    return True


async def seed(db: AsyncSession) -> bool:
    """Returns False when the demo account already exists."""
    settings = get_settings()
    if settings.is_production:
        raise RuntimeError("Seeding is for local development. ENVIRONMENT is production.")
    if settings.demo_user_password is None:
        raise RuntimeError("Set DEMO_USER_PASSWORD in api/.env before seeding.")
    email = settings.demo_user_email.lower()
    if existing := await db.scalar(select(User.id).where(User.email == email)):
        demo_id = await db.scalar(
            select(Organization.id)
            .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
            .where(OrganizationMember.user_id == existing, Organization.is_demo)
            .limit(1)
        )
        if demo_id and await add_sample_results(db, demo_id, existing):
            await db.commit()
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
    await db.flush()
    await add_sample_results(db, organization.id, user.id)
    await db.commit()
    return True


async def main() -> int:
    try:
        async with get_sessionmaker()() as db:
            created = await seed(db)
    except RuntimeError as exc:
        print(f"Seeding refused: {exc}", file=sys.stderr)
        return 1
    except SQLAlchemyError as exc:
        print(f"Seeding failed. Is the schema up to date? ({type(exc).__name__})", file=sys.stderr)
        return 1
    finally:
        await get_engine().dispose()
    print("Demo account and sample data created." if created else "Demo account already exists.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
