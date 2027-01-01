"""The LangGraph workflow: coordinator, project context, one specialised agent, and a check of its answer."""

import json
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from mcp import Client, MCPError

from app.agents import code as source
from app.agents.llm import LLM, AgentError, InvalidOutput
from app.agents.registry import AGENTS, COORDINATOR, ROUTER_PROMPT, SHARED_RULES, TOOL_PROMPT, Agent
from app.agents.schemas import ArchitectureResult, CodeReviewResult, Result, Route, TestingResult
from app.core.config import get_settings
from app.integrations.github import GitHubRepository
from app.integrations.mcp_server import build_server

MAX_ATTEMPTS = 2

StepCallback = Callable[[dict[str, Any]], Awaitable[None]]


class State(TypedDict, total=False):
    agent: str  # Empty for a chat message until the coordinator has chosen.
    input: dict[str, Any]
    history: list[dict[str, str]]
    project: str
    files: dict[str, str]
    material: str
    result: Result
    problems: list[str]
    attempts: int
    reply: str


def fenced_code(text: str) -> tuple[str, str]:
    """The longest fenced block of a chat message, and the text around it."""
    parts = text.split("```")
    blocks = parts[1::2]
    if not blocks:
        return text, ""
    block = max(blocks, key=len)
    first, _, rest = block.partition("\n")
    code = rest if rest and " " not in first.strip() else block
    return code.strip("\n"), " ".join(p.strip() for p in parts[0::2]).strip()


def chat_input(agent: str, message: str) -> dict[str, Any]:
    """Places a chat message in the fields that the chosen agent expects."""
    if agent in ("requirements", "architecture"):
        return {"description": message}
    if agent in ("code_review", "testing"):
        code, note = fenced_code(message)
        return {"code": code, "filename": "", "focus" if agent == "code_review" else "framework": note}
    if agent == "bugs":
        return {"error_message": "", "stack_trace": "", "logs": message, "code": ""}
    return {"kind": "other", "log": message, "configuration": ""}


class Workflow:
    """One run. Limits: total time (set by the caller), model calls, tool calls, attempts and input size."""

    def __init__(self, llm: LLM, on_step: StepCallback, repo: GitHubRepository | None = None) -> None:
        self.llm = llm
        self.on_step = on_step
        self.repo = repo
        self.settings = get_settings()

    @asynccontextmanager
    async def step(self, name: str) -> AsyncIterator[dict[str, Any]]:
        record: dict[str, Any] = {"name": name, "detail": ""}
        started = time.monotonic()
        try:
            yield record
        except AgentError as exc:
            record["detail"] = str(exc)
            raise
        finally:
            record["ms"] = int((time.monotonic() - started) * 1000)
            await self.on_step(record)

    # Nodes

    async def coordinate(self, state: State) -> State:
        async with self.step("Coordinator") as step:
            if state.get("agent"):
                # The person chose the agent by opening its page, so no model call is needed.
                step["detail"] = f"Started the {AGENTS[state['agent']].name}"
                return {}
            message = state["input"]["message"]
            route = await self.llm.structured(
                COORDINATOR,
                [
                    {"role": "system", "content": ROUTER_PROMPT},
                    {"role": "user", "content": self.conversation(state) + wrap("Latest message", message)},
                ],
                Route,
            )
            if route.agent == "none":
                step["detail"] = "Answered directly"
                return {"reply": route.reply.strip() or "Tell me more about what you need, and paste the text or code."}
            step["detail"] = f"Chose the {AGENTS[route.agent].name}"
            return {"agent": route.agent, "input": chat_input(route.agent, message)}

    async def gather(self, state: State) -> State:
        agent = AGENTS[state["agent"]]
        async with self.step("Project context") as step:
            data, sections, files = state["input"], [], {}
            if state.get("project"):
                sections.append(wrap("Project", state["project"]))
            if state.get("history"):
                sections.append(self.conversation(state))
            paths = data.get("paths") or []
            if self.repo and paths:
                async with repository_tools(self.repo) as tools:
                    for path in paths:
                        text, failed = await call_tool(tools, "read_file", {"path": path, "ref": data.get("ref", "")})
                        if failed:
                            raise AgentError(f"{path}: {text}")
                        # Kept without line numbers. They are added again below.
                        files[path] = "\n".join(line.partition("| ")[2] for line in text.splitlines())
            if data.get("code"):
                files[data.get("filename") or "pasted code"] = data["code"]
            for name, text in files.items():
                sections.append(wrap(f"File {name}", source.numbered(text)))
                language = source.detect_language("" if name == "pasted code" else name, text)
                if language:
                    structure = source.outline(language, text)
                    broken = source.syntax_errors(language, text)
                    if broken:
                        structure.append(f"The parser found {broken} syntax problem(s) in this file.")
                    if structure:
                        sections.append(wrap(f"Structure of {name} ({language})", "\n".join(structure)))
            for key, value in data.items():
                if value and isinstance(value, str) and key not in ("code", "filename", "ref"):
                    sections.append(wrap(key.replace("_", " ").capitalize(), value))
            material = "\n\n".join(sections)
            limit = self.settings.ai_max_input_chars
            if len(material) > limit:
                raise AgentError(f"The text is too long ({len(material):,} characters). The limit is {limit:,}.")
            details = ["Project details" if state.get("project") else "No project", f"{len(files)} file(s)"]
            step["detail"] = ", ".join(details)
        if self.repo and agent.uses_tools:
            material += await self.investigate(agent, self.repo, material)
        return {"files": files, "material": material, "attempts": 0, "problems": []}

    async def investigate(self, agent: Agent, repo: GitHubRepository, material: str) -> str:
        """Lets the model look around in the repository through the read-only MCP tools."""
        used = len(material)
        found: list[str] = []
        limit = self.settings.agent_max_tool_calls
        async with self.step("Repository tools") as step, repository_tools(repo) as tools:
            offered: list[dict[str, Any]] = [
                {
                    "type": "function",
                    "function": {"name": t.name, "description": t.description or "", "parameters": t.input_schema},
                }
                for t in (await tools.list_tools()).tools
            ]
            allowed = {t["function"]["name"] for t in offered}
            messages: list[Any] = [
                {"role": "system", "content": f"{agent.prompt}\n\n{SHARED_RULES}\n\n{TOOL_PROMPT}"},
                {"role": "user", "content": material},
            ]
            calls = 0
            # One model call stays in reserve for the answer and one for a correction.
            while calls < limit and self.llm.calls < self.llm.max_calls - 2:
                message = await self.llm.with_tools(agent.key, messages, offered)
                if not message.tool_calls:
                    break
                messages.append(message.model_dump(exclude_none=True, include={"role", "content", "tool_calls"}))
                for call in message.tool_calls:
                    calls += 1
                    name = call.function.name if call.type == "function" else ""
                    if calls > limit or name not in allowed:
                        text = "This tool is not available." if name not in allowed else "The tool limit is reached."
                    else:
                        try:
                            arguments = json.loads(call.function.arguments or "{}")
                            text, _ = await call_tool(tools, name, arguments)
                        except (ValueError, TypeError):
                            text = "The arguments are not valid JSON."
                        room = self.settings.ai_max_input_chars - used
                        text = text[: max(room, 0)]
                        used += len(text)
                        found.append(wrap(f"Tool {name} {call.function.arguments}"[:300], text))
                    messages.append({"role": "tool", "tool_call_id": call.id, "content": text or "No room left."})
            step["detail"] = f"{len(found)} read-only call(s) to {repo.full_name}"
        return "".join(f"\n\n{section}" for section in found)

    def specialist(self, agent: Agent) -> Any:
        async def run(state: State) -> State:
            attempts = state["attempts"] + 1
            async with self.step(agent.name) as step:
                step["detail"] = "Wrote the result" if attempts == 1 else "Corrected the result"
                content = state["material"]
                if state["problems"]:
                    content += "\n\nYour last answer had these problems. Correct them:\n- " + "\n- ".join(
                        state["problems"]
                    )
                messages = [
                    {"role": "system", "content": f"{agent.prompt}\n\n{SHARED_RULES}"},
                    {"role": "user", "content": content},
                ]
                try:
                    result = await self.llm.structured(agent.key, messages, agent.result)
                except InvalidOutput as exc:
                    if attempts >= MAX_ATTEMPTS:
                        raise
                    step["detail"] = str(exc)
                    return {"attempts": attempts, "problems": [str(exc)]}
                return {"attempts": attempts, "result": result, "problems": []}

        return run

    async def check(self, state: State) -> State:
        """Checks the facts that code can check. The rest needs a person."""
        if state["problems"]:
            return {}
        async with self.step("Check") as step:
            result, problems = review_result(state["result"], state["files"])
            last = state["attempts"] >= MAX_ATTEMPTS
            step["detail"] = "; ".join(problems) or "Structure and references are valid"
            return {"result": result, "problems": [] if last else problems}

    # Assembly

    def build(self) -> Any:
        graph = StateGraph(State)
        graph.add_node("coordinate", self.coordinate)
        graph.add_node("gather", self.gather)
        graph.add_node("check", self.check)
        for key, agent in AGENTS.items():
            graph.add_node(key, self.specialist(agent))
            graph.add_edge(key, "check")
        graph.add_edge(START, "coordinate")
        graph.add_conditional_edges("coordinate", lambda s: END if s.get("reply") else "gather", ["gather", END])
        graph.add_conditional_edges("gather", lambda s: s["agent"], list(AGENTS))
        graph.add_conditional_edges("check", lambda s: s["agent"] if s["problems"] else END, [*AGENTS, END])
        return graph.compile()

    async def run(self, state: State) -> State:
        return await self.build().ainvoke(state, {"recursion_limit": 12})

    @staticmethod
    def conversation(state: State) -> str:
        lines = [f"{m['role']}: {m['content']}" for m in state.get("history") or []]
        return wrap("Earlier messages", "\n\n".join(lines)) + "\n\n" if lines else ""


def wrap(title: str, text: str) -> str:
    # The closing tag cannot be forged from inside the material.
    text = text.replace("</material", "<\\/material")
    title = title.replace('"', "'").replace(">", "")
    return f'<material name="{title}">\n{text}\n</material>'


@asynccontextmanager
async def repository_tools(repo: GitHubRepository) -> AsyncIterator[Client]:
    """The MCP client runs in a task group, which would wrap an error in a group and hide its message."""
    failure: AgentError | None = None
    async with Client(build_server(repo)) as tools:
        try:
            yield tools
        except AgentError as exc:
            failure = exc
    if failure:
        raise failure


async def call_tool(client: Client, name: str, arguments: dict[str, Any]) -> tuple[str, bool]:
    try:
        result = await client.call_tool(name, arguments)
    except MCPError as exc:
        return exc.error.message, True
    text = "\n".join(c.text for c in result.content if c.type == "text")
    return text.removeprefix(f"Error executing tool {name}: "), result.is_error


def review_result(result: Result, files: dict[str, str]) -> tuple[Result, list[str]]:
    """Removes references that do not exist and names what the model should correct."""
    problems: list[str] = []
    if isinstance(result, CodeReviewResult):
        lengths = {name: len(text.splitlines()) for name, text in files.items()}
        for finding in result.findings:
            if finding.file not in lengths:
                if len(lengths) == 1:
                    finding.file = next(iter(lengths))
                else:
                    problems.append(f'Finding "{finding.title}" names a file that was not submitted.')
                    finding.start_line = finding.end_line = None
                    continue
            start, end = finding.start_line, finding.end_line
            if start is not None and not 1 <= start <= (end or start) <= lengths[finding.file]:
                problems.append(f'Finding "{finding.title}" points to lines that do not exist.')
                finding.start_line = finding.end_line = None
        order = ["critical", "high", "medium", "low", "info"]
        result.findings.sort(key=lambda f: order.index(f.severity))
    elif isinstance(result, TestingResult):
        if not result.test_cases or not result.test_code.strip():
            problems.append("The answer needs test cases and test code.")
        else:
            language = source.detect_language(result.test_filename or "x", result.test_code)
            if language and source.syntax_errors(language, result.test_code):
                problems.append(f"The {language} test code has a syntax error.")
    elif isinstance(result, ArchitectureResult):
        names = {c.name for c in result.components}
        entities = {e.name for e in result.database_entities}
        if any(c.source not in names or c.target not in names for c in result.connections):
            problems.append("Connections may only use names from components.")
            result.connections = [c for c in result.connections if c.source in names and c.target in names]
        if any(r.source not in entities or r.target not in entities for r in result.relationships):
            problems.append("Relationships may only use names from database_entities.")
            result.relationships = [r for r in result.relationships if r.source in entities and r.target in entities]
    return result, problems
