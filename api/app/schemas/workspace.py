import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.auth import LoginEmail
from app.schemas.common import ApiModel, InputModel, Name

Role = Literal["viewer", "member", "admin", "owner"]


class OrganizationIn(InputModel):
    name: Name


class OrganizationOut(ApiModel):
    id: uuid.UUID
    name: str
    is_demo: bool
    created_at: datetime


class MemberIn(InputModel):
    email: LoginEmail
    role: Role = "member"


class MemberRoleIn(InputModel):
    role: Role


class MemberOut(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    role: str
    joined_at: datetime


class ProjectIn(InputModel):
    name: Name
    description: str = Field("", max_length=5000)
    tech_stack: str = Field("", max_length=300)


class ProjectPatch(InputModel):
    name: Name | None = None
    description: str | None = Field(None, max_length=5000)
    tech_stack: str | None = Field(None, max_length=300)
    status: Literal["active", "archived"] | None = None


class ProjectOut(ApiModel):
    id: uuid.UUID
    name: str
    description: str
    tech_stack: str
    status: str
    is_sample: bool
    created_at: datetime
    updated_at: datetime


# "owner/name", in the characters GitHub allows.
RepoName = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=140, pattern=r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")
]
Branch = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200, pattern=r"^[\w./-]+$")]


class RepositoryIn(InputModel):
    full_name: RepoName
    default_branch: Branch = "main"
    project_id: uuid.UUID | None = None


class RepositoryPatch(InputModel):
    default_branch: Branch | None = None
    project_id: uuid.UUID | None = None


class RepositoryOut(ApiModel):
    id: uuid.UUID
    full_name: str
    provider: str
    default_branch: str
    project_id: uuid.UUID | None
    is_sample: bool
    created_at: datetime


class NotificationOut(ApiModel):
    id: uuid.UUID
    title: str
    body: str
    link: str | None
    read_at: datetime | None
    created_at: datetime


class ActivityOut(ApiModel):
    id: uuid.UUID
    action: str
    summary: str
    link: str | None
    is_sample: bool
    created_at: datetime


class AgentRunOut(ApiModel):
    id: uuid.UUID
    agent: str
    status: str
    title: str
    project_id: uuid.UUID | None
    error: str | None
    model: str | None
    input_tokens: int
    output_tokens: int
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    is_sample: bool


class AgentRunDetail(AgentRunOut):
    steps: list[Any]
    link: str | None = None


class RepositoryStatus(BaseModel):
    description: str
    private: bool
    default_branch: str
    language: str | None
    archived: bool


class RepositoryFiles(BaseModel):
    paths: list[str]
    truncated: bool


class StatsOut(BaseModel):
    projects: int
    requirements: int
    code_reviews: int
    tests: int
    sample_projects: int
    sample_requirements: int
    sample_code_reviews: int
    sample_tests: int


class DayCount(BaseModel):
    day: str
    runs: int


class OverviewOut(BaseModel):
    stats: StatsOut
    activity: list[ActivityOut]
    projects: list[ProjectOut]
    runs: list[AgentRunOut]
    runs_per_day: list[DayCount]


class SearchHit(BaseModel):
    kind: str
    id: uuid.UUID
    title: str
    link: str
