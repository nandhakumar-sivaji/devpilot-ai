"""All models, imported together so that Alembic sees every table."""

from app.models.ai import (
    AgentRun,
    ArchitectureDesign,
    BugReport,
    CodeReview,
    Conversation,
    DevopsAnalysis,
    Message,
    Requirement,
    TestGeneration,
    UsageRecord,
)
from app.models.user import AuthSession, EmailToken, User
from app.models.workspace import (
    ActivityLog,
    AuditLog,
    Notification,
    Organization,
    OrganizationMember,
    Project,
    Repository,
)

__all__ = [
    "ActivityLog",
    "AgentRun",
    "ArchitectureDesign",
    "AuditLog",
    "AuthSession",
    "BugReport",
    "CodeReview",
    "Conversation",
    "DevopsAnalysis",
    "EmailToken",
    "Message",
    "Notification",
    "Organization",
    "OrganizationMember",
    "Project",
    "Repository",
    "Requirement",
    "TestGeneration",
    "UsageRecord",
    "User",
]
