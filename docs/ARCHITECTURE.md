# Architecture

```mermaid
flowchart LR
    Browser -->|"cookies, same origin"| Web["Website<br>Next.js, port 3100"]
    Web -->|"/api/*"| API["API<br>FastAPI, port 8100"]
    API --> PG[("PostgreSQL<br>port 5433")]
    API -->|queue a run| Redis[("Redis<br>port 6379")]
    Redis --> Worker["Agent worker<br>Celery and LangGraph"]
    Worker --> PG
    Worker --> AI["AI provider<br>OpenAI-compatible"]
    Worker -->|read only| GitHub
```

The browser only talks to the website's address. Next.js forwards `/api/*` to the API, so the session cookies are first-party and no cross-origin access is needed.

## Parts

| Folder | Part | Responsibility |
| --- | --- | --- |
| `web/src/app` | Pages | Routes, titles and layouts |
| `web/src/features` | Features | One folder for each area, such as `assistants` or `projects` |
| `web/src/services/api.ts` | API client | Adds the workspace and CSRF headers, and renews an expired session once |
| `api/app/api/v1` | Endpoints | Validation, roles and status codes |
| `api/app/services` | Services | Accounts, email, agent runs, logs |
| `api/app/repositories/tenant.py` | Queries | Every query for workspace data filters on the workspace |
| `api/app/agents` | Agents | Prompts, schemas, workflow, code parsing, diagrams |
| `api/app/integrations` | Integrations | GitHub client and MCP server |
| `api/app/worker.py` | Worker | Takes runs from the queue |

## An agent run

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant R as Redis
    participant W as Worker
    participant M as AI provider
    B->>A: POST /requirements
    A->>A: check role, limits and input, remove secrets
    A->>R: queue the run id
    A-->>B: 202 with the run
    R->>W: run id
    W->>M: prompt and answer schema
    M-->>W: structured answer
    W->>W: check the answer, save it
    loop every 1.5 seconds
        B->>A: GET /agents/runs/{id}
        A-->>B: status and finished steps
    end
```

The queue carries only the run's id. The input stays in PostgreSQL.

## Decisions

| Decision | Reason |
| --- | --- |
| Runs happen in a worker, not in the request | A model can need minutes. A closed browser tab does not lose the result |
| The page polls instead of using a socket | Fewer moving parts. One small request every 1.5 seconds, only while a run is active |
| Mermaid text is built by code from structured data | A model cannot produce a diagram with broken syntax |
| No pgvector | It is needed for semantic search in documents, which does not exist yet |
| Other workspaces' records give 404 | The answer does not reveal that a record exists |
| Private PostgreSQL server in `.local/pgdata` | An existing PostgreSQL installation is never changed |
