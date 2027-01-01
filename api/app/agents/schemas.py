"""What each agent accepts and what it must return.

The result models are sent to the language model as a JSON schema, checked again when the answer arrives,
and used once more when a person saves an edited result.
"""

import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.schemas.common import InputModel

LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=60_000)]
RepoPath = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]
Ref = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200, pattern=r"^[\w./-]*$")]


class AgentInput(InputModel):
    project_id: uuid.UUID | None = None


class RepositoryInput(AgentInput):
    """Agents that can read a repository the workspace has added."""

    repository_id: uuid.UUID | None = None
    paths: list[RepoPath] = Field(default_factory=list, max_length=5)
    ref: Ref = ""


class DescriptionInput(AgentInput):
    description: Annotated[LongText, Field(min_length=10, max_length=20_000)]


class RequirementsInput(DescriptionInput):
    pass


class ArchitectureInput(DescriptionInput):
    pass


class CodeInput(RepositoryInput):
    code: LongText = ""
    filename: str = Field("", max_length=200)

    @model_validator(mode="after")
    def check_source(self) -> "CodeInput":
        if not self.code and not (self.repository_id and self.paths):
            raise ValueError("Paste some code, or choose a repository and at least one file.")
        return self


class CodeReviewInput(CodeInput):
    focus: str = Field("", max_length=1000)


class TestingInput(CodeInput):
    framework: str = Field("", max_length=100)


class BugsInput(RepositoryInput):
    error_message: LongText = ""
    stack_trace: LongText = ""
    logs: LongText = ""
    code: LongText = ""

    @model_validator(mode="after")
    def check_evidence(self) -> "BugsInput":
        if not (self.error_message or self.stack_trace or self.logs):
            raise ValueError("Add an error message, a stack trace or a log.")
        return self


DevopsKind = Literal["ci", "docker", "nginx", "deployment", "aws", "environment", "other"]


class DevopsInput(RepositoryInput):
    kind: DevopsKind = "other"
    log: Annotated[LongText, Field(min_length=10)]
    configuration: LongText = ""


class Result(BaseModel):
    model_config = ConfigDict(extra="forbid")


Level = Literal["high", "medium", "low"]
Severity = Literal["critical", "high", "medium", "low", "info"]


class FunctionalRequirement(Result):
    title: str
    description: str
    priority: Literal["must", "should", "could"]


class NonFunctionalRequirement(Result):
    category: str
    description: str


class UserStory(Result):
    role: str
    goal: str
    benefit: str
    acceptance_criteria: list[str]


class Recommendation(Result):
    title: str
    reason: str


class DevelopmentTask(Result):
    title: str
    description: str
    size: Literal["small", "medium", "large"]


class RequirementsResult(Result):
    title: str
    summary: str
    functional_requirements: list[FunctionalRequirement]
    non_functional_requirements: list[NonFunctionalRequirement]
    user_stories: list[UserStory]
    acceptance_criteria: list[str]
    technical_recommendations: list[Recommendation]
    development_tasks: list[DevelopmentTask]
    open_questions: list[str]


class ArchitectureComponent(Result):
    name: str
    responsibility: str
    technology: str
    kind: Literal["client", "service", "worker", "database", "cache", "queue", "external"]


class Connection(Result):
    source: str
    target: str
    label: str


class Endpoint(Result):
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
    path: str
    purpose: str


class EntityField(Result):
    name: str
    type: str
    key: Literal["primary", "foreign", "none"]


class Entity(Result):
    name: str
    purpose: str
    fields: list[EntityField]


class Relationship(Result):
    source: str
    target: str
    kind: Literal["one_to_one", "one_to_many", "many_to_many"]


class Phase(Result):
    name: str
    goals: list[str]


class ArchitectureResult(Result):
    title: str
    summary: str
    recommended_architecture: str
    reasoning: str
    components: list[ArchitectureComponent]
    connections: list[Connection]
    api_endpoints: list[Endpoint]
    database_entities: list[Entity]
    relationships: list[Relationship]
    technology_recommendations: list[Recommendation]
    development_phases: list[Phase]
    risks: list[str]


class Finding(Result):
    title: str
    category: Literal["bug", "quality", "security", "maintainability", "performance", "duplication", "naming"]
    severity: Severity
    file: str
    start_line: int | None
    end_line: int | None
    explanation: str
    recommendation: str
    suggested_patch: str | None


class CodeReviewResult(Result):
    title: str
    summary: str
    findings: list[Finding]
    not_checked: list[str]


class TestCase(Result):
    __test__ = False

    name: str
    kind: Literal["unit", "integration", "edge_case", "validation", "api", "regression"]
    scenario: str
    expected: str


class TestingResult(Result):
    __test__ = False

    title: str
    summary: str
    framework: str
    test_cases: list[TestCase]
    test_filename: str
    test_code: str
    assumptions: list[str]


class RootCause(Result):
    cause: str
    likelihood: Level
    evidence: str


class RelevantFile(Result):
    file: str
    line: int | None
    reason: str


class RegressionTest(Result):
    name: str
    scenario: str


class BugsResult(Result):
    title: str
    summary: str
    root_causes: list[RootCause]
    relevant_files: list[RelevantFile]
    debugging_steps: list[str]
    proposed_fix: str
    fix_code: str | None
    regression_tests: list[RegressionTest]


class Problem(Result):
    title: str
    severity: Severity
    evidence: str
    explanation: str


class Remedy(Result):
    title: str
    steps: list[str]
    command: str | None
    risk: Literal["read_only", "changes_configuration", "can_cause_downtime"]


class DevopsResult(Result):
    title: str
    summary: str
    problems: list[Problem]
    recommendations: list[Remedy]
    verification_steps: list[str]
    prevention: list[str]


AgentKey = Literal["requirements", "architecture", "code_review", "testing", "bugs", "devops"]


class Route(Result):
    """The coordinator's decision for a chat message."""

    agent: Literal["requirements", "architecture", "code_review", "testing", "bugs", "devops", "none"]
    reply: str
