"""A stand-in for an AI provider. It speaks the Chat Completions protocol and returns fixed answers.

Only tests use it. The application has no such answers: without a provider it reports that none is configured.
"""

import json
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

STUB = "Test provider answer."
FAIL = "stub-provider-failure"  # Material with this word gets an error, for the browser tests.

ANSWERS: dict[str, dict[str, Any]] = {
    "RequirementsResult": {
        "title": "Customer management",
        "summary": f"{STUB} A system to store and find customers.",
        "functional_requirements": [
            {"title": "Customer records", "description": "Create, read, change and delete.", "priority": "must"}
        ],
        "non_functional_requirements": [{"category": "Security", "description": "Only signed-in people have access."}],
        "user_stories": [
            {
                "role": "sales person",
                "goal": "find a customer by name",
                "benefit": "I can answer a call quickly",
                "acceptance_criteria": ["Search ignores case.", "Results have pages of 20."],
            }
        ],
        "acceptance_criteria": ["A deleted customer no longer appears in search."],
        "technical_recommendations": [{"title": "PostgreSQL", "reason": "The description asks for it."}],
        "development_tasks": [{"title": "Create the table", "description": "With an index on name.", "size": "small"}],
        "open_questions": ["Who may delete a customer?"],
    },
    "ArchitectureResult": {
        "title": "Customer platform",
        "summary": f"{STUB} One web application, one service and one database.",
        "recommended_architecture": "Modular monolith",
        "reasoning": "One team can run it.",
        "components": [
            {"name": "Web app", "responsibility": "Pages", "technology": "Next.js", "kind": "client"},
            {"name": 'API "v1"', "responsibility": "Rules", "technology": "FastAPI", "kind": "service"},
            {"name": "Database", "responsibility": "Records", "technology": "PostgreSQL", "kind": "database"},
        ],
        "connections": [
            {"source": "Web app", "target": 'API "v1"', "label": "HTTPS; JSON"},
            {"source": 'API "v1"', "target": "Database", "label": "SQL"},
        ],
        "api_endpoints": [{"method": "GET", "path": "/customers", "purpose": "List customers"}],
        "database_entities": [
            {
                "name": "customers",
                "purpose": "People who buy",
                "fields": [
                    {"name": "id", "type": "uuid", "key": "primary"},
                    {"name": "name", "type": "varchar(120)", "key": "none"},
                ],
            },
            {
                "name": "orders",
                "purpose": "Purchases",
                "fields": [{"name": "customer_id", "type": "uuid", "key": "foreign"}],
            },
        ],
        "relationships": [{"source": "customers", "target": "orders", "kind": "one_to_many"}],
        "technology_recommendations": [{"title": "FastAPI", "reason": "Typed requests."}],
        "development_phases": [{"name": "Foundation", "goals": ["Sign-in", "Customer records"]}],
        "risks": ["Search may slow down with many records."],
    },
    "CodeReviewResult": {
        "title": "Average function",
        "summary": f"{STUB} The function fails for an empty list.",
        "findings": [
            {
                "title": "Unclear name",
                "category": "naming",
                "severity": "low",
                "file": "stats.py",
                "start_line": 1,
                "end_line": 1,
                "explanation": "The name f does not say what the function does.",
                "recommendation": "Rename it to average.",
                "suggested_patch": None,
            },
            {
                "title": "Division by zero",
                "category": "bug",
                "severity": "high",
                "file": "stats.py",
                "start_line": 2,
                "end_line": 2,
                "explanation": "An empty list makes the length zero.",
                "recommendation": "Return early for an empty list.",
                "suggested_patch": "    return sum(v) / len(v) if v else 0.0",
            },
        ],
        "not_checked": ["The callers of this function."],
    },
    "TestingResult": {
        "title": "Average function tests",
        "summary": f"{STUB} Tests for normal and empty input.",
        "framework": "pytest",
        "test_cases": [
            {"name": "average of numbers", "kind": "unit", "scenario": "Two numbers", "expected": "Their mean"},
            {"name": "empty list", "kind": "edge_case", "scenario": "No numbers", "expected": "An error"},
        ],
        "test_filename": "test_stats.py",
        "test_code": "from stats import f\n\n\ndef test_average():\n    assert f([1, 3]) == 2\n",
        "assumptions": ["The function is in stats.py."],
    },
    "BugsResult": {
        "title": "Missing user record",
        "summary": f"{STUB} The code reads a name from nothing.",
        "root_causes": [
            {"cause": "The query found no user.", "likelihood": "high", "evidence": "'NoneType' has no attribute"}
        ],
        "relevant_files": [{"file": "app/users.py", "line": 12, "reason": "The last line of the trace."}],
        "debugging_steps": ["Log the user id before the query."],
        "proposed_fix": "Return 404 when the user does not exist.",
        "fix_code": "if user is None:\n    raise NotFound()",
        "regression_tests": [{"name": "unknown user", "scenario": "Request an id that does not exist."}],
    },
    "DevopsResult": {
        "title": "Build runs out of space",
        "summary": f"{STUB} The image build filled the disk.",
        "problems": [
            {
                "title": "No space left",
                "severity": "high",
                "evidence": "no space left on device",
                "explanation": "The runner's disk is full.",
            }
        ],
        "recommendations": [
            {
                "title": "Look at the disk",
                "steps": ["Check the free space."],
                "command": "df -h",
                "risk": "read_only",
            }
        ],
        "verification_steps": ["Run the build again."],
        "prevention": ["Delete old build caches every week."],
    },
}


def route(text: str) -> dict[str, str]:
    latest = text.rsplit('name="Latest message"', 1)[-1].lower()
    for word, agent in (
        ("review", "code_review"),
        ("test", "testing"),
        ("traceback", "bugs"),
        ("docker", "devops"),
        ("architecture", "architecture"),
        ("requirement", "requirements"),
    ):
        if word in latest:
            return {"agent": agent, "reply": ""}
    return {"agent": "none", "reply": f"{STUB} Tell me what you want to build."}


class Provider:
    """Records requests, and can be told to fail or to give a particular answer next."""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.keys: list[str] = []
        self.next: list[Any] = []
        self.app = FastAPI()
        self.app.add_api_route("/v1/chat/completions", self.complete, methods=["POST"])

    async def complete(self, request: Request) -> JSONResponse:
        body = await request.json()
        self.requests.append(body)
        self.keys.append(request.headers.get("authorization", ""))
        message: dict[str, Any] = {"role": "assistant", "content": None, "refusal": None}
        finish = "stop"
        planned = self.next.pop(0) if self.next else None
        if FAIL in str(body["messages"][-1]["content"]):
            planned = 401
        if isinstance(planned, int):
            return JSONResponse({"error": {"message": "stub failure", "type": "stub"}}, planned)
        if body.get("tools"):
            if isinstance(planned, list):
                finish = "tool_calls"
                message["tool_calls"] = [
                    {
                        "id": f"call_{len(self.requests)}_{i}",
                        "type": "function",
                        "function": {"name": name, "arguments": json.dumps(arguments)},
                    }
                    for i, (name, arguments) in enumerate(planned)
                ]
            else:
                message["content"] = "Done."
        else:
            name = body["response_format"]["json_schema"]["name"]
            answer = planned or (route(body["messages"][-1]["content"]) if name == "Route" else ANSWERS[name])
            message["content"] = answer if isinstance(answer, str) else json.dumps(answer)
        return JSONResponse(
            {
                "id": "chatcmpl-stub",
                "object": "chat.completion",
                "created": 0,
                "model": body["model"],
                "choices": [{"index": 0, "message": message, "finish_reason": finish, "logprobs": None}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
            }
        )
