"""Agent runs from the request to the saved result. Only the AI provider and GitHub are replaced."""

import base64
import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from functools import partial

import httpx
import httpx2
import openai
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from mcp import Client
from pydantic import SecretStr
from sqlalchemy import select, update

from app.agents import code, diagrams, llm
from app.agents.registry import AGENTS
from app.agents.schemas import ArchitectureResult
from app.core.config import get_settings
from app.core.redis import get_redis
from app.integrations import github
from app.integrations.mcp_server import build_server
from app.models import AgentRun, Message
from app.services import runs
from app.utils.redact import MARK, redact
from tests.ai_stub import ANSWERS, STUB, Provider
from tests.conftest import Browser, Register

CODE = "def f(v):\n    return sum(v) / len(v)\n"
FAKE_KEY = "sk-" + "test" * 8

INPUTS = {
    "requirements": {"description": "Create a customer management system with search."},
    "architecture": {"description": "A customer platform for one small team."},
    "code_review": {"code": CODE, "filename": "stats.py"},
    "testing": {"code": CODE, "filename": "stats.py", "framework": "pytest"},
    "bugs": {"error_message": "'NoneType' has no attribute 'name'", "stack_trace": "File app/users.py, line 12"},
    "devops": {"kind": "docker", "log": "write /layer: no space left on device"},
}


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> Provider:
    stub = Provider()
    client = partial(httpx2.AsyncClient, transport=httpx2.ASGITransport(app=stub.app), base_url="http://ai.test/v1")
    monkeypatch.setattr(llm, "AsyncOpenAI", lambda **options: openai.AsyncOpenAI(**options | {"http_client": client()}))
    settings = get_settings()
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("stub-key"))
    monkeypatch.setattr(settings, "openai_base_url", "http://ai.test/v1")
    monkeypatch.setattr(settings, "ai_max_retries", 0)
    return stub


@pytest.fixture
async def worker(monkeypatch: pytest.MonkeyPatch) -> list[uuid.UUID]:
    """Collects queued runs, so that a test decides when each one is executed."""
    queue: list[uuid.UUID] = []
    monkeypatch.setattr(runs, "send", queue.append)
    await get_redis().set(runs.WORKER_KEY, "1", ex=60)
    return queue


async def work(queue: list[uuid.UUID]) -> None:
    while queue:
        await runs.execute(queue.pop(0))


async def run_of(browser: Browser, run_id: str) -> dict:
    return (await browser.get(f"/agents/runs/{run_id}")).json()


# The six agents


@pytest.mark.parametrize("key", list(AGENTS))
async def test_agent_result_is_saved_edited_and_deleted(key, signed_up: Register, provider, worker) -> None:
    ada = await signed_up()
    agent = AGENTS[key]
    project = (await ada.post("/projects", json={"name": "Shop", "tech_stack": "FastAPI"})).json()
    started = await ada.post(f"/{agent.path}", json=INPUTS[key] | {"project_id": project["id"]})
    assert started.status_code == 202, started.text
    assert started.json()["status"] == "queued"
    await work(worker)

    run = await run_of(ada, started.json()["id"])
    assert run["status"] == "succeeded", run
    assert (run["input_tokens"], run["output_tokens"]) == (100, 50)
    assert [s["name"] for s in run["steps"]] == ["Coordinator", "Project context", agent.name, "Check"]
    assert "Technology: FastAPI" in provider.requests[0]["messages"][1]["content"]
    assert provider.requests[0]["response_format"]["json_schema"]["strict"] is True

    listed = (await ada.get(f"/{agent.path}", params={"project_id": project["id"]})).json()
    assert listed["total"] == 1
    item = listed["items"][0]["id"]
    assert run["link"] == f"{agent.page}/{item}"
    saved = (await ada.get(f"/{agent.path}/{item}")).json()
    assert saved["result"]["summary"].startswith(STUB)

    changed = saved["result"] | {"summary": "Edited by Ada", "title": "New title"}
    assert (await ada.patch(f"/{agent.path}/{item}", json={"result": changed})).status_code == 200
    again = (await ada.get(f"/{agent.path}/{item}")).json()
    assert (again["title"], again["result"]["summary"]) == ("New title", "Edited by Ada")
    broken = await ada.patch(f"/{agent.path}/{item}", json={"result": {"summary": "x"}})
    assert broken.json()["error"]["code"] == "invalid_result"

    assert (await ada.delete(f"/{agent.path}/{item}")).status_code == 204
    assert (await ada.get(f"/{agent.path}/{item}")).status_code == 404


async def test_results_and_runs_are_separate_for_each_workspace(signed_up: Register, provider, worker) -> None:
    ada, eve = await signed_up("ada"), await signed_up("eve")
    run = (await ada.post("/requirements", json=INPUTS["requirements"])).json()
    await work(worker)
    item = (await ada.get("/requirements")).json()["items"][0]["id"]
    for path in (f"/requirements/{item}", f"/agents/runs/{run['id']}"):
        assert (await eve.get(path)).status_code == 404
    assert (await eve.patch(f"/requirements/{item}", json={"title": "Mine"})).status_code == 404
    assert (await eve.delete(f"/requirements/{item}")).status_code == 404
    assert (await eve.get("/requirements")).json()["total"] == 0
    project = (await ada.post("/projects", json={"name": "Private"})).json()
    foreign = INPUTS["requirements"] | {"project_id": project["id"]}
    assert (await eve.post("/requirements", json=foreign)).status_code == 404


async def test_a_viewer_can_read_but_not_run(signed_up: Register, provider, worker) -> None:
    ada, bob = await signed_up("ada"), await signed_up("bob")
    await ada.post(f"/organizations/{ada.org_id}/members", json={"email": "bob@example.com", "role": "viewer"})
    bob.headers["X-Organization-Id"] = ada.org_id
    assert (await bob.get("/requirements")).status_code == 200
    assert (await bob.post("/requirements", json=INPUTS["requirements"])).status_code == 403
    assert (await bob.post("/conversations", json={"message": "Hello"})).status_code == 403


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("requirements", {"description": "short"}),
        ("code-reviews", {"code": ""}),
        ("testing", {"paths": ["a.py"]}),
        ("bugs", {"code": CODE}),
        ("devops", {"kind": "docker", "log": ""}),
        ("requirements", INPUTS["requirements"] | {"surprise": 1}),
    ],
)
async def test_incomplete_input_is_refused(path, body, signed_up: Register, provider, worker) -> None:
    ada = await signed_up()
    assert (await ada.post(f"/{path}", json=body)).status_code == 422
    assert not worker


# Without a provider or a worker there is no result at all


async def test_without_a_key_nothing_is_invented(signed_up: Register, worker, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "openai_api_key", None)
    ada = await signed_up()
    answer = await ada.post("/requirements", json=INPUTS["requirements"])
    assert (answer.status_code, answer.json()["error"]["code"]) == (503, "ai_not_configured")
    assert (await ada.get("/agents")).json()["configured"] is False
    assert (await ada.get("/agents/runs")).json()["total"] == 0


async def test_without_a_worker_the_request_is_refused(signed_up: Register, provider) -> None:
    await get_redis().delete(runs.WORKER_KEY)
    ada = await signed_up()
    answer = await ada.post("/requirements", json=INPUTS["requirements"])
    assert answer.json()["error"]["code"] == "worker_offline"


@pytest.mark.parametrize(("status", "words"), [(401, "API key"), (429, "rate limit"), (500, "returned an error")])
async def test_provider_failure_is_recorded_and_can_be_retried(
    status, words, signed_up: Register, provider, worker
) -> None:
    ada = await signed_up()
    provider.next = [status]
    run_id = (await ada.post("/requirements", json=INPUTS["requirements"])).json()["id"]
    await work(worker)
    run = await run_of(ada, run_id)
    assert run["status"] == "failed"
    assert words in run["error"]
    assert (await ada.get("/requirements")).json()["total"] == 0

    retried = await ada.post(f"/agents/runs/{run_id}/retry")
    assert retried.status_code == 202
    await work(worker)
    assert (await run_of(ada, retried.json()["id"]))["status"] == "succeeded"
    assert (await ada.post(f"/agents/runs/{retried.json()['id']}/retry")).status_code == 409


async def test_temporary_provider_errors_are_retried(signed_up: Register, provider, worker, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "ai_max_retries", 1)
    provider.next = [503]
    ada = await signed_up()
    run_id = (await ada.post("/requirements", json=INPUTS["requirements"])).json()["id"]
    await work(worker)
    assert (await run_of(ada, run_id))["status"] == "succeeded"
    assert len(provider.requests) == 2


async def test_an_answer_with_the_wrong_structure_is_asked_again(signed_up: Register, provider, worker) -> None:
    ada = await signed_up()
    provider.next = ['{"title": "only a title"}']
    run_id = (await ada.post("/requirements", json=INPUTS["requirements"])).json()["id"]
    await work(worker)
    assert (await run_of(ada, run_id))["status"] == "succeeded"
    assert "had these problems" in provider.requests[1]["messages"][1]["content"]

    provider.next = ["not json", "still not json"]
    run_id = (await ada.post("/requirements", json=INPUTS["requirements"])).json()["id"]
    await work(worker)
    assert "expected structure" in (await run_of(ada, run_id))["error"]


async def test_a_run_is_stopped_after_the_time_limit(signed_up: Register, provider, worker, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "agent_timeout_seconds", 0)
    ada = await signed_up()
    run_id = (await ada.post("/requirements", json=INPUTS["requirements"])).json()["id"]
    await work(worker)
    assert "too long" in (await run_of(ada, run_id))["error"]


async def test_limits_and_stale_runs(signed_up: Register, provider, worker, monkeypatch, db) -> None:
    monkeypatch.setattr(get_settings(), "ai_max_active_runs", 1)
    ada = await signed_up()
    first = (await ada.post("/requirements", json=INPUTS["requirements"])).json()["id"]
    assert (await ada.post("/requirements", json=INPUTS["requirements"])).json()["error"]["code"] == "too_many_runs"
    await db.execute(update(AgentRun).values(status="running", started_at=datetime.now(UTC) - timedelta(hours=2)))
    await db.commit()
    assert (await run_of(ada, first))["status"] == "failed"
    monkeypatch.setattr(get_settings(), "ai_daily_run_limit", 1)
    assert (await ada.post("/requirements", json=INPUTS["requirements"])).json()["error"]["code"] == "daily_limit"


async def test_a_run_is_executed_once(signed_up: Register, provider, worker) -> None:
    ada = await signed_up()
    await ada.post("/requirements", json=INPUTS["requirements"])
    worker.append(worker[0])
    await work(worker)
    assert (await ada.get("/requirements")).json()["total"] == 1


# Secrets and references


async def test_secrets_reach_neither_the_provider_nor_the_database(signed_up: Register, provider, worker, db) -> None:
    ada = await signed_up()
    body = {"code": f'KEY = "{FAKE_KEY}"\npassword = "hunter2-very-long"\n', "filename": "stats.py"}
    await ada.post("/code-reviews", json=body)
    await work(worker)
    stored = await db.scalar(select(AgentRun))
    everything = json.dumps([provider.requests, stored.input])
    assert FAKE_KEY not in everything
    assert "hunter2" not in everything
    assert MARK in everything
    assert stored.steps[0] == {"name": "Secret filter", "ms": 0, "detail": "Removed 2 value(s)"}


@pytest.mark.parametrize(
    "secret",
    [
        "ghp_" + "a1" * 18,
        "AKIA" + "ABCD1234" * 2,
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.c2lnbmF0dXJl",
        "-----BEGIN RSA PRIVATE KEY-----\nMIIE\n-----END RSA PRIVATE KEY-----",
        "postgresql://app:pa55word@db/shop",
        "DB_PASSWORD=pa55word",
        "Authorization: Bearer abcdefgh12345678",
        '{"api_key": "abcd1234"}',
    ],
)
def test_secret_formats(secret: str) -> None:
    cleaned, count = redact(f"before {secret} after")
    assert count == 1, cleaned
    assert cleaned.startswith("before ")
    assert "pa55word" not in cleaned
    assert "abcd1234" not in cleaned


def test_ordinary_code_is_left_alone() -> None:
    text = "password = form.password\ntoken = request.headers['x']\nTOKEN = os.environ['TOKEN']\nif api_key == '':"
    assert redact(text) == (text, 0)


async def test_findings_with_wrong_lines_are_corrected(signed_up: Register, provider, worker) -> None:
    ada = await signed_up()
    wrong = json.loads(json.dumps(ANSWERS["CodeReviewResult"]))
    wrong["findings"][0] |= {"start_line": 90, "end_line": 91}
    provider.next = [wrong, wrong]
    await ada.post("/code-reviews", json=INPUTS["code_review"])
    await work(worker)
    assert "do not exist" in provider.requests[1]["messages"][1]["content"]
    item = (await ada.get("/code-reviews")).json()["items"][0]["id"]
    findings = (await ada.get(f"/code-reviews/{item}")).json()["result"]["findings"]
    assert [f["severity"] for f in findings] == ["high", "low"]
    assert findings[0]["start_line"] == 2
    # Still wrong after the correction, so the reference is removed instead of shown.
    assert findings[1]["start_line"] is None


# Conversations


async def test_coordinator_routes_or_answers(signed_up: Register, provider, worker) -> None:
    ada, eve = await signed_up("ada"), await signed_up("eve")
    chat = (await ada.post("/conversations", json={"message": "Hello there"})).json()
    assert chat["run"]["status"] == "queued"
    busy = await ada.post(f"/conversations/{chat['id']}/messages", json={"message": "Are you there?"})
    assert busy.status_code == 409
    await work(worker)
    chat = (await ada.get(f"/conversations/{chat['id']}")).json()
    assert [m["role"] for m in chat["messages"]] == ["user", "assistant"]
    assert chat["run"] is None

    message = f"Please review this:\n```python\n{CODE}```"
    await ada.post(f"/conversations/{chat['id']}/messages", json={"message": message})
    await work(worker)
    chat = (await ada.get(f"/conversations/{chat['id']}")).json()
    assert "/dashboard/code-review/" in chat["messages"][-1]["content"]
    assert "Hello there" in provider.requests[1]["messages"][1]["content"]
    assert "2|     return sum(v)" in provider.requests[2]["messages"][1]["content"]

    provider.next = [500]
    await ada.post(f"/conversations/{chat['id']}/messages", json={"message": "Again"})
    await work(worker)
    chat = (await ada.get(f"/conversations/{chat['id']}")).json()
    assert chat["run"]["status"] == "failed"

    assert (await eve.get(f"/conversations/{chat['id']}")).status_code == 404
    assert (await ada.delete(f"/conversations/{chat['id']}")).status_code == 204


async def test_a_colleague_cannot_read_or_retry_a_private_chat(signed_up: Register, provider, worker, db) -> None:
    ada, bob = await signed_up("ada"), await signed_up("bob")
    await ada.post(f"/organizations/{ada.org_id}/members", json={"email": "bob@example.com", "role": "admin"})
    bob.headers["X-Organization-Id"] = ada.org_id
    provider.next = [500]
    chat = (await ada.post("/conversations", json={"message": "My private idea"})).json()
    await work(worker)
    assert (await bob.get(f"/conversations/{chat['id']}")).status_code == 404
    run = (await bob.get("/agents/runs")).json()["items"][0]
    assert "private" not in json.dumps(run)
    assert (await bob.post(f"/agents/runs/{run['id']}/retry")).status_code == 404
    retried = await ada.post(f"/agents/runs/{run['id']}/retry")
    assert retried.status_code == 202
    await work(worker)
    assert len(list(await db.scalars(select(Message)))) == 2


async def test_usage_is_counted_for_each_agent(signed_up: Register, provider, worker) -> None:
    ada = await signed_up()
    await ada.post("/requirements", json=INPUTS["requirements"])
    await ada.post("/conversations", json={"message": "Hello"})
    await work(worker)
    usage = (await ada.get("/usage", params={"days": 7})).json()
    assert (usage["calls"], usage["input_tokens"], usage["output_tokens"]) == (2, 200, 100)
    assert {a["agent"] for a in usage["by_agent"]} == {"requirements", "coordinator"}
    assert (len(usage["per_day"]), usage["per_day"][-1]["input_tokens"], usage["runs_today"]) == (7, 200, 2)


# GitHub and MCP

Handler = Callable[[httpx.Request], httpx.Response]


def fake_github(seen: list[httpx.Request]) -> Handler:
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        path = request.url.path.removeprefix("/repos/acme/shop")
        secret_file = f'def total(x):\n    return x\n\nKEY = "{FAKE_KEY}"\n'
        answers: dict[str, object] = {
            "": {"full_name": "acme/shop", "private": False, "default_branch": "main", "language": "Python"},
            "/git/trees/main": {
                "tree": [{"path": "app/users.py", "type": "blob"}, {"path": "app", "type": "tree"}],
                "truncated": False,
            },
            "/contents/app/users.py": {
                "type": "file",
                "size": 60,
                "encoding": "base64",
                "content": base64.b64encode(secret_file.encode()).decode(),
            },
            "/issues": [
                {"number": 7, "title": "Crash", "state": "open"},
                {"number": 8, "title": "A pull request", "state": "open", "pull_request": {}},
            ],
            "/pulls": [{"number": 8, "title": "A pull request", "state": "open"}],
            "/commits/main/check-runs": {
                "check_runs": [{"name": "tests", "status": "completed", "conclusion": "failure", "output": {}}]
            },
            "/installation": {"id": 5},
        }
        if path == "/app/installations/5/access_tokens":
            return httpx.Response(201, json={"token": "installation-token"})
        return httpx.Response(200, json=answers[path]) if path in answers else httpx.Response(404, json={})

    return handle


@pytest.fixture
def requests_to_github(monkeypatch: pytest.MonkeyPatch) -> list[httpx.Request]:
    seen: list[httpx.Request] = []

    class FakeGitHub(httpx.AsyncClient):
        def __init__(self, **options: object) -> None:
            super().__init__(transport=httpx.MockTransport(fake_github(seen)), **options)

    monkeypatch.setattr(github.httpx, "AsyncClient", FakeGitHub)
    return seen


async def test_mcp_tools_are_read_only_and_filtered(requests_to_github) -> None:
    async with github.GitHubRepository("acme/shop", "main") as repo, Client(build_server(repo)) as client:
        tools = (await client.list_tools()).tools
        assert {t.name for t in tools} == {
            "repository_info",
            "list_files",
            "read_file",
            "pull_requests",
            "issues",
            "test_results",
        }
        assert all(t.annotations and t.annotations.read_only_hint for t in tools)
        # The repository is fixed by the server, so the model cannot ask for another one.
        assert not any("repo" in name for t in tools for name in t.input_schema["properties"])

        async def call(name: str, **arguments: object) -> str:
            result = await client.call_tool(name, arguments)
            return result.content[0].text

        assert "acme/shop" in await call("repository_info")
        assert "app/users.py" in await call("list_files", folder="app")
        text = await call("read_file", path="app/users.py", start_line=2)
        assert text.startswith("2|     return x")
        assert FAKE_KEY not in text
        assert "Crash" in await call("issues")
        assert "A pull request" not in await call("issues")
        assert "A pull request" in await call("pull_requests")
        assert "failure" in await call("test_results")
        missing = await client.call_tool("read_file", {"path": "../../user"})
        assert missing.is_error
        assert "not valid" in missing.content[0].text
    assert {r.method for r in requests_to_github} == {"GET"}


async def test_the_bug_investigator_reads_the_repository(
    signed_up: Register, provider, worker, requests_to_github
) -> None:
    ada = await signed_up()
    repo = (await ada.post("/repositories", json={"full_name": "acme/shop"})).json()
    assert (await ada.get(f"/repositories/{repo['id']}/status")).json()["private"] is False
    assert (await ada.get(f"/repositories/{repo['id']}/files")).json()["paths"] == ["app/users.py"]
    provider.next = [[("read_file", {"path": "app/users.py"}), ("delete_file", {"path": "x"})]]
    run_id = (await ada.post("/bugs", json=INPUTS["bugs"] | {"repository_id": repo["id"]})).json()["id"]
    await work(worker)
    run = await run_of(ada, run_id)
    assert run["status"] == "succeeded", run
    assert {"name": "Repository tools", "detail": "1 read-only call(s) to acme/shop"}.items() <= run["steps"][2].items()
    final = provider.requests[-1]["messages"][1]["content"]
    assert "def total(x)" in final
    assert FAKE_KEY not in final


async def test_a_provider_error_during_tool_use_keeps_its_message(
    signed_up: Register, provider, worker, requests_to_github
) -> None:
    ada = await signed_up()
    repo = (await ada.post("/repositories", json={"full_name": "acme/shop"})).json()
    provider.next = [401]
    run = (await ada.post("/bugs", json=INPUTS["bugs"] | {"repository_id": repo["id"]})).json()
    await work(worker)
    assert "refused the API key" in (await run_of(ada, run["id"]))["error"]


async def test_a_review_reads_the_chosen_files(signed_up: Register, provider, worker, requests_to_github) -> None:
    ada = await signed_up()
    repo = (await ada.post("/repositories", json={"full_name": "acme/shop"})).json()
    body = {"repository_id": repo["id"], "paths": ["app/users.py"]}
    await ada.post("/code-reviews", json=body)
    failed = (await ada.post("/code-reviews", json=body | {"paths": ["nothing.py"]})).json()
    await work(worker)
    prompt = provider.requests[0]["messages"][1]["content"]
    assert "1| def total(x):" in prompt
    assert "function_definition total: 1-2" in prompt
    error = (await run_of(ada, failed["id"]))["error"]
    assert error == "nothing.py: GitHub did not find this. It may be private, or the name may be wrong."


async def test_the_github_app_serves_only_listed_workspaces(requests_to_github, tmp_path, monkeypatch) -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = tmp_path / "app.pem"
    pem.write_bytes(
        key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    )
    allowed, other = uuid.uuid4(), uuid.uuid4()
    settings = get_settings()
    monkeypatch.setattr(settings, "github_app_id", "123")
    monkeypatch.setattr(settings, "github_app_private_key_path", pem)
    monkeypatch.setattr(settings, "github_app_workspaces", str(allowed))
    async with github.GitHubRepository("acme/shop", "main", other) as repo:
        await repo.info()
    assert [r.url.path for r in requests_to_github] == ["/repos/acme/shop"]
    assert "authorization" not in requests_to_github[0].headers
    requests_to_github.clear()
    async with github.GitHubRepository("acme/shop", "main", allowed) as repo:
        await repo.info()
    issued = json.loads(requests_to_github[1].content)
    assert issued["repositories"] == ["shop"]
    assert set(issued["permissions"].values()) == {"read"}
    assert requests_to_github[2].headers["authorization"] == "Bearer installation-token"


# Code structure and diagrams


def test_code_structure() -> None:
    assert code.detect_language("a/b.tsx", "") == "tsx"
    assert code.detect_language("notes.txt", CODE) is None
    assert code.detect_language("", CODE) == "python"
    assert code.outline("python", "class A:\n    def b(self):\n        pass\n") == [
        "class_definition A: 1-3",
        "function_definition b: 2-3",
    ]
    assert code.syntax_errors("python", CODE) == 0
    assert code.syntax_errors("python", "def f(:\n") > 0


def test_diagrams_escape_names() -> None:
    result = ArchitectureResult.model_validate(ANSWERS["ArchitectureResult"])
    drawn = diagrams.architecture(result) or ""
    assert 'n1["API #34;v1#34;"]' in drawn
    assert 'n0 -->|"HTTPS#59; JSON"| n1' in drawn
    assert "customers ||--o{ orders" in (diagrams.database(result) or "")
