# API reference

All addresses start with `/api/v1`. Interactive documentation with every field is at <http://localhost:8100/docs> while the API runs in development.

## Conventions

- Sign-in uses cookies. Requests that change something need the header `X-CSRF-Token` with the value of the `dp_csrf` cookie.
- `X-Organization-Id` selects the workspace. Without it, the user's first workspace is used.
- Lists take `page` and `page_size` (at most 100) and return `items`, `total`, `page`, `page_size`.
- Errors have one form: `{"error": {"code": "...", "message": "...", "details": null}}`.

| Status | Meaning |
| --- | --- |
| 401 | Not signed in |
| 403 | The role is too low, or the CSRF or origin check failed |
| 404 | Not found, or in another workspace |
| 409 | Conflict, for example a duplicate |
| 422 | Invalid input. `details` names the fields |
| 429 | Too many attempts, too many active runs, or the daily limit |
| 503 | No AI provider (`ai_not_configured`), or no worker (`worker_offline`) |

## Accounts

| Method and path | Purpose |
| --- | --- |
| `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout` | Sessions |
| `GET /auth/me` | The user and their workspaces |
| `POST /auth/forgot-password`, `/auth/reset-password` | New password |
| `POST /auth/verify-email`, `/auth/resend-verification` | Email confirmation |
| `PATCH /users/me`, `POST /users/me/password` | Profile and password |

## Workspace

| Method and path | Role | Purpose |
| --- | --- | --- |
| `GET, POST /organizations` | signed in | List and create workspaces |
| `GET, PATCH /organizations/{id}` | viewer, admin | Read and rename |
| `GET, POST /organizations/{id}/members` | viewer, admin | List and add members |
| `PATCH, DELETE /organizations/{id}/members/{user_id}` | admin | Change a role, remove a member |
| `GET, POST /projects` | viewer, member | List (`q`, `status`) and create |
| `GET, PATCH, DELETE /projects/{id}` | viewer, member, admin | Read, change or archive, delete |
| `GET, POST /repositories` | viewer, member | List (`q`, `project_id`) and add |
| `GET, PATCH, DELETE /repositories/{id}` | viewer, member, admin | Read, change, remove |
| `GET /repositories/{id}/status`, `/files` | viewer | Ask GitHub whether it is readable, list files |
| `GET /dashboard/overview`, `/activity`, `/search?q=` | viewer | Dashboard |
| `GET /notifications`, `POST /notifications/read` | viewer | Notifications |

## Assistants

The same endpoints exist under `/requirements`, `/architecture`, `/code-reviews`, `/testing`, `/bugs` and `/devops`.

| Method and path | Role | Purpose |
| --- | --- | --- |
| `POST /{assistant}` | member | Starts a run. Answers 202 with the run |
| `GET /{assistant}` | viewer | Saved results (`q`, `project_id`) |
| `GET /{assistant}/{id}` | viewer | One result. Architecture adds Mermaid text in `diagrams` |
| `PATCH /{assistant}/{id}` | member | Saves an edited `title` or `result` |
| `DELETE /{assistant}/{id}` | author or admin | Deletes a result |

| Assistant | Input |
| --- | --- |
| requirements, architecture | `description` |
| code-reviews | `code` and `filename`, or `repository_id` and `paths`. Optional `focus` |
| testing | The same. Optional `framework` |
| bugs | One or more of `error_message`, `stack_trace`, `logs`. Optional `code`, `repository_id` |
| devops | `kind`, `log`. Optional `configuration`, `repository_id` |

All accept an optional `project_id`.

| Method and path | Role | Purpose |
| --- | --- | --- |
| `GET /agents` | viewer | Whether a provider and a worker are ready, and the result schemas |
| `GET /agents/runs`, `/agents/runs/{id}` | viewer | History (`agent`, `status`), and one run with steps |
| `POST /agents/runs/{id}/retry` | member | Starts a failed run again |
| `GET, POST /conversations` | viewer, member | Your conversations, and a new one with its first `message` |
| `GET, DELETE /conversations/{id}` | viewer, member | Read and delete |
| `POST /conversations/{id}/messages` | member | Sends a message |
| `GET /usage?days=30` | viewer | Tokens by assistant and by day |

`GET /health/live` and `GET /health/ready` are for monitoring and need no sign-in.
