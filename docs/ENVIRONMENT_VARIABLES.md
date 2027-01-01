# Environment variables

Real values belong in `.env` files, which Git ignores. The `.env.example` files list every setting. The API checks its settings when it starts and stops with a clear message if one is unsafe.

## `.env`, used by the scripts and Docker Compose

| Name | Example | Meaning |
| --- | --- | --- |
| `POSTGRES_DB` | `devpilot_db` | Application database |
| `POSTGRES_PORT` | `5433` | Port of the private database server |
| `POSTGRES_ADMIN_USER`, `POSTGRES_ADMIN_PASSWORD` | generated | Only used to create the application user |
| `POSTGRES_APP_USER`, `POSTGRES_APP_PASSWORD` | generated | Least-privilege user of the API |
| `REDIS_PORT`, `API_PORT`, `WEB_PORT` | `6379`, `8100`, `3100` | Local ports |
| `DEVPILOT_PG_BIN` | | Folder with the PostgreSQL programs, if they are not found |

## `api/.env`

| Name | Default | Meaning |
| --- | --- | --- |
| `ENVIRONMENT` | `development` | `production` refuses unsafe settings and the demo account |
| `DATABASE_URL` | required | `postgresql+asyncpg://user:password@host:port/name`. URL-encode the password |
| `DATABASE_HOST` | | Replaces host and port in `DATABASE_URL`. Used by Docker Compose |
| `REDIS_URL` | `redis://127.0.0.1:6379/3` | Queue, rate limits, worker status. All keys start with `devpilot:` |
| `SECRET_KEY` | required | At least 32 random characters. Signs tokens |
| `WEB_URL` | `http://localhost:3100` | Address in the browser. Must be https in production |
| `ENABLE_API_DOCS` | on, except in production | Swagger at `/docs` |
| `TRUSTED_PROXIES` | `127.0.0.1,::1` | Proxies whose `X-Forwarded-For` is believed |
| `ACCESS_TOKEN_MINUTES`, `SESSION_HOURS`, `REMEMBER_ME_DAYS` | `15`, `12`, `30` | Session lengths |
| `EMAIL_PROVIDER` | `console` | `smtp` sends real email with the `SMTP_*` settings and `EMAIL_FROM` |
| `DEMO_USER_EMAIL`, `DEMO_USER_PASSWORD` | | Local demo account. Refused in production |

### AI provider and limits

| Name | Default | Meaning |
| --- | --- | --- |
| `OPENAI_API_KEY` | | Empty turns the assistants off |
| `OPENAI_BASE_URL` | OpenAI | Another provider with an OpenAI-compatible API |
| `OPENAI_MODEL` | `gpt-6.2-sol` | Must support structured outputs and function calling |
| `AI_TIMEOUT_SECONDS`, `AI_MAX_RETRIES` | `120`, `2` | For one model call |
| `AI_MAX_INPUT_CHARS`, `AI_MAX_OUTPUT_TOKENS` | `120000`, `16000` | Size of one call |
| `AI_DAILY_RUN_LIMIT`, `AI_MAX_ACTIVE_RUNS` | `100`, `3` | For one workspace |
| `AGENT_TIMEOUT_SECONDS` | `300` | For one run |
| `AGENT_MAX_MODEL_CALLS`, `AGENT_MAX_TOOL_CALLS` | `8`, `8` | For one run |

### GitHub and tracing

| Name | Meaning |
| --- | --- |
| `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY_PATH`, `GITHUB_APP_WORKSPACES` | Private repositories, see [GITHUB_INTEGRATION.md](GITHUB_INTEGRATION.md) |
| `OTEL_ENDPOINT` | Address of an OTLP collector, for example `http://localhost:4318` |
| `LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | Sends the traces to Langfuse |

## `web/.env.local`

| Name | Meaning |
| --- | --- |
| `API_URL` | Address of the API as the Next.js server sees it. Fixed when the site is built |
| `NEXT_PUBLIC_GITHUB_URL` | Link in the footer. Visible to everyone |

Never put a secret in a `NEXT_PUBLIC_` variable. It becomes part of the public JavaScript.
