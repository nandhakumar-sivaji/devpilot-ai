# AI agent architecture

One LangGraph workflow serves the assistant pages and the AI Workspace. It is in `api/app/agents/graph.py`.

```mermaid
flowchart TD
    Start([Run]) --> C[Coordinator]
    C -->|general question| Reply([Answer])
    C --> G["Project context<br>project, files, code structure"]
    G -.->|bugs and DevOps| T["Repository tools<br>MCP, read only"]
    T -.-> G
    G --> S["One specialised agent"]
    S --> K{Check}
    K -->|problem, once| S
    K --> Save([Saved result])
```

| Agent | Page | Result |
| --- | --- | --- |
| Coordinator | AI Workspace | Chooses an agent, or answers directly |
| Requirements Analyst | Requirements | Requirements, stories, criteria, tasks, open questions |
| Architecture Designer | Architecture | Components, API, entities, phases, two diagrams |
| Code Reviewer | Code Review | Findings with severity, lines and suggested patch |
| Testing Engineer | Testing | Test cases and a test file, which is not executed |
| Bug Investigator | Bug Investigation | Ranked causes, steps, fix, regression tests |
| DevOps Assistant | DevOps Assistant | Problems, remedies marked with their risk |

When a person opens an assistant's page the choice is already made, so the coordinator does not call the model.

## What is done by code, not by a model

| Task | How |
| --- | --- |
| Removing secrets | Patterns in `utils/redact.py`, before anything is stored or sent |
| Functions, classes and syntax errors of the submitted code | Tree-sitter, `agents/code.py` |
| Checking that a finding's file and lines exist | `review_result` in `agents/graph.py` |
| Checking that generated test code parses | Tree-sitter |
| Mermaid diagrams | Built from the structured answer, `agents/diagrams.py` |

A result that fails a check goes back to the agent once, with the list of problems. A line number that is still wrong is removed.

## Structured output

Each agent has a Pydantic model in `agents/schemas.py`. It is sent to the provider as a strict JSON schema, checks the answer, checks edits by people, and builds the edit form in the browser.

## Limits

| Limit | Default |
| --- | --- |
| Time for one run, for one model call | 300 s, 120 s |
| Model calls, tool calls for one run | 8, 8 |
| Input for one run | 120,000 characters |
| Active runs, runs a day for one workspace | 3, 100 |
| Retries for connection errors, 429 and 5xx | 2 |

A run that a stopped worker left behind is marked as failed, and can be started again. Every model call is counted in `usage_records`, also when the run fails later. One exception: an answer that does not match the schema is not counted, because the client library rejects it before it reports the tokens.

## Untrusted text

Code, logs and repository files can contain text that tries to give orders to the model. The defence has layers:

1. The material is wrapped in tags, and the prompt says that it is data.
2. The model can only return the fields of a schema. It cannot start another action.
3. The tools only read, only from the repository that the person chose, and only eight times.
4. A person decides what happens with the result.

This lowers the risk. It cannot remove it, so read results with care.

## MCP

`api/app/integrations/mcp_server.py` is a Model Context Protocol server with six read-only tools: `repository_info`, `list_files`, `read_file`, `pull_requests`, `issues` and `test_results`. The Bug Investigator and the DevOps Assistant use it when a repository is chosen. The other MCP client you use can start it for a public repository:

```json
{
  "mcpServers": {
    "devpilot-repository": {
      "command": "D:\\path\\to\\devpilot-ai\\api\\.venv\\Scripts\\python.exe",
      "args": ["-m", "app.integrations.mcp_server", "owner/name"],
      "cwd": "D:\\path\\to\\devpilot-ai\\api"
    }
  }
}
```

## Monitoring

Set `OTEL_ENDPOINT` or the Langfuse keys to export traces of requests, runs and model calls. They contain names, durations, models and token counts. They never contain prompts, code or answers.

## Evaluation

`api/evals` sends five synthetic cases through the real agents, and a judge model scores the answers with [Ragas](https://docs.ragas.io): whether they are grounded in the input, and whether they meet a written expectation. One case is correct code, and one is a log that tries to give the model an order. It needs an API key and costs tokens, so it is not part of the tests. Ragas has many dependencies and gets its own environment:

```powershell
cd api
python -m venv .venv-evals
.venv-evals\Scripts\python.exe -m pip install -r requirements\evals.txt
.venv\Scripts\python.exe -m evals.answers
.venv-evals\Scripts\python.exe evals\score.py
```

Set `EVAL_JUDGE_MODEL` to let a different model judge. The results are in `.local\evals`. The scores are the opinion of a model, so read the reasons.

## Add an agent

1. Add input and result models to `agents/schemas.py`, and a table to `models/ai.py` with a migration.
2. Add an entry to `agents/registry.py`. The endpoints and the workflow follow from it.
3. Add a page, a form in `features/assistants/config.ts` and a view in `views.tsx`.
4. Add an answer to `api/tests/ai_stub.py`. The shared tests then cover the new agent.
