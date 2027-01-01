import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, StringConstraints

from app.schemas.common import ApiModel, InputModel
from app.schemas.workspace import AgentRunOut

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
MessageText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)]


class ArtifactRow(ApiModel):
    id: uuid.UUID
    title: str
    project_id: uuid.UUID | None
    is_sample: bool
    created_at: datetime
    updated_at: datetime


class ArtifactOut(ArtifactRow):
    agent_run_id: uuid.UUID | None
    created_by: uuid.UUID | None
    input: dict[str, Any]
    result: dict[str, Any]
    diagrams: dict[str, str] = {}


class ArtifactPatch(InputModel):
    title: Title | None = None
    result: dict[str, Any] | None = None


class AgentInfo(BaseModel):
    key: str
    name: str
    description: str
    path: str
    page: str
    uses_repository_tools: bool
    result_schema: dict[str, Any]


class AgentsOut(BaseModel):
    configured: bool
    worker_online: bool
    model: str | None
    runs_today: int
    daily_limit: int
    agents: list[AgentInfo]


class ConversationIn(InputModel):
    project_id: uuid.UUID | None = None
    message: MessageText


class MessageIn(InputModel):
    message: MessageText


class ConversationOut(ApiModel):
    id: uuid.UUID
    title: str
    project_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class MessageOut(ApiModel):
    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    agent_run_id: uuid.UUID | None


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]
    # The run that answers the newest message, while it works or after it failed.
    run: AgentRunOut | None


class UsageByAgent(BaseModel):
    agent: str
    model: str
    calls: int
    input_tokens: int
    output_tokens: int


class UsageDay(BaseModel):
    day: str
    input_tokens: int
    output_tokens: int


class UsageOut(BaseModel):
    days: int
    calls: int
    input_tokens: int
    output_tokens: int
    runs_today: int
    daily_limit: int
    by_agent: list[UsageByAgent]
    per_day: list[UsageDay]
