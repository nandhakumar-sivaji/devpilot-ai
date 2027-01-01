# Database

PostgreSQL, accessed with SQLAlchemy. Alembic migrations are in `api/migrations/versions`.

```mermaid
erDiagram
    users ||--o{ organization_members : has
    organizations ||--o{ organization_members : has
    users ||--o{ auth_sessions : has
    users ||--o{ email_tokens : has
    organizations ||--o{ projects : owns
    projects ||--o{ repositories : groups
    organizations ||--o{ agent_runs : owns
    agent_runs ||--o| results : produces
    projects ||--o{ results : groups
    agent_runs ||--o{ usage_records : has
    organizations ||--o{ conversations : owns
    users ||--o{ conversations : starts
    conversations ||--o{ messages : has
```

`results` stands for six tables with the same columns, one for each assistant.

| Table | Content |
| --- | --- |
| `users` | Accounts. Email in lower case, Argon2 password hash |
| `auth_sessions` | Signed-in browsers. Only hashes of refresh tokens |
| `email_tokens` | Single-use links for password reset and confirmation, hashed |
| `organizations`, `organization_members` | Workspaces and roles |
| `projects`, `repositories` | Projects, and references to GitHub repositories |
| `requirements`, `architecture_designs`, `code_reviews`, `test_generations`, `bug_reports`, `devops_analyses` | Saved results: `title`, `input` and `result` as JSON, author, run |
| `agent_runs` | Every run: status, steps, error, model, tokens |
| `usage_records` | Tokens of every model call |
| `conversations`, `messages` | AI Workspace |
| `notifications`, `activity_logs` | Dashboard |
| `audit_logs` | Security events. They stay when a user or workspace is deleted |

## Rules

- Primary keys are UUIDs. Times are stored with a time zone.
- Workspace tables have `organization_id`. A foreign key on `(organization_id, project_id)` makes it impossible to link a row to a project of another workspace.
- Result tables are JSON because their form differs by assistant. The API checks each one against a schema before it saves it.
- `is_sample` marks demo data, which the interface labels **Sample**.
- The application user can use its two databases and nothing else. It is not a superuser.
- pgvector is not used. It comes with semantic search, which is on the roadmap.

## Commands

```powershell
scripts\migrate.ps1
cd api
.venv\Scripts\python.exe -m alembic revision --autogenerate -m "Describe the change"
.venv\Scripts\python.exe -m alembic check
```
