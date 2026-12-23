import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, declared_attr, mapped_column
from sqlalchemy.schema import SchemaItem

from app.database.base import Base, CreatedMixin, IdMixin, TimestampMixin
from app.models.workspace import TenantMixin, project_key


class AgentRun(IdMixin, CreatedMixin, TenantMixin, Base):
    """One execution of an agent, successful or not."""

    __tablename__ = "agent_runs"
    __table_args__ = (
        project_key(),
        CheckConstraint("status in ('queued', 'running', 'succeeded', 'failed')", name="status"),
        Index("ix_agent_runs_org_created", "organization_id", "created_at"),
    )

    project_id: Mapped[uuid.UUID | None] = mapped_column(index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    agent: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(16), default="queued", server_default="queued")
    title: Mapped[str] = mapped_column(String(200))
    input: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    steps: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    error: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(String(100))
    input_tokens: Mapped[int] = mapped_column(default=0, server_default="0")
    output_tokens: Mapped[int] = mapped_column(default=0, server_default="0")
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]
    is_sample: Mapped[bool] = mapped_column(default=False, server_default="false")


class ArtifactMixin(IdMixin, TimestampMixin, TenantMixin):
    """Columns shared by the saved results of the six agents."""

    project_id: Mapped[uuid.UUID | None] = mapped_column(index=True)
    title: Mapped[str] = mapped_column(String(200))
    input: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    result: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    is_sample: Mapped[bool] = mapped_column(default=False, server_default="false")

    @declared_attr
    def agent_run_id(cls) -> Mapped[uuid.UUID | None]:
        return mapped_column(ForeignKey("agent_runs.id", ondelete="SET NULL"), unique=True)

    @declared_attr
    def created_by(cls) -> Mapped[uuid.UUID | None]:
        return mapped_column(ForeignKey("users.id", ondelete="SET NULL"))

    @declared_attr.directive
    def __table_args__(cls) -> tuple[SchemaItem, ...]:
        name = cls.__tablename__  # type: ignore[attr-defined]
        return (project_key(), Index(f"ix_{name}_org_created", "organization_id", "created_at"))


class Requirement(ArtifactMixin, Base):
    __tablename__ = "requirements"


class ArchitectureDesign(ArtifactMixin, Base):
    __tablename__ = "architecture_designs"


class CodeReview(ArtifactMixin, Base):
    __tablename__ = "code_reviews"


class TestGeneration(ArtifactMixin, Base):
    __test__ = False  # Stops pytest from collecting this class.
    __tablename__ = "test_generations"


class BugReport(ArtifactMixin, Base):
    __tablename__ = "bug_reports"


class DevopsAnalysis(ArtifactMixin, Base):
    __tablename__ = "devops_analyses"


class Conversation(IdMixin, TimestampMixin, TenantMixin, Base):
    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("organization_id", "id"), project_key())

    project_id: Mapped[uuid.UUID | None] = mapped_column(index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))


class Message(IdMixin, CreatedMixin, Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("role in ('user', 'assistant')", name="role"),
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    agent_run_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("agent_runs.id", ondelete="SET NULL"))


class UsageRecord(IdMixin, CreatedMixin, TenantMixin, Base):
    __tablename__ = "usage_records"
    __table_args__ = (Index("ix_usage_records_org_created", "organization_id", "created_at"),)

    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    agent_run_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("agent_runs.id", ondelete="SET NULL"))
    agent: Mapped[str] = mapped_column(String(32))
    model: Mapped[str] = mapped_column(String(100))
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
