# Local setup

## Windows without Docker

### What you need

| Tool | Version | Note |
| --- | --- | --- |
| [Python](https://www.python.org) | 3.12 or newer | Developed with 3.13 |
| [Node.js](https://nodejs.org) | 22.13 or newer | |
| [PostgreSQL](https://www.postgresql.org/download/) | 15 or newer | Only its programs are used. Your existing server is not touched |
| Redis | 5 or newer | Listening on port 6379. On Windows, use [Memurai](https://www.memurai.com) or Redis in WSL |

### Install and start

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

`setup.ps1` creates the missing `.env` files, installs the packages, creates a private PostgreSQL server in `.local\pgdata`, applies the migrations and adds the demo account. You can run it again at any time. It never overwrites an `.env` file.

`start.ps1` starts the database, the API, the agent worker and the website, and checks that each one answers. Add `-Production` for the optimized website, which needs less memory.

| Address | What |
| --- | --- |
| <http://localhost:3100> | Website |
| <http://localhost:3100/login> | Login |
| <http://localhost:8100/docs> | API documentation |
| `localhost:5433` | PostgreSQL |

These ports differ from the usual 3000, 8000 and 5432, so that DevPilot AI can run next to other projects. Change them in `.env`, and in `DATABASE_URL` in `api\.env`.

### Sign in

The demo account is for local development only. Its email address and password are `DEMO_USER_EMAIL` and `DEMO_USER_PASSWORD` in `api\.env`. `setup.ps1` generates the password unless you pass `-DemoPassword`.

### Connect an AI provider

Set `OPENAI_API_KEY` in `api\.env`, then run `stop.ps1` and `start.ps1`. Without a key everything works except the assistants, which say that no provider is connected. Costs of the provider are yours. `AI_DAILY_RUN_LIMIT` limits the runs of each workspace.

### Scripts

| Script | What it does |
| --- | --- |
| `setup.ps1` | Prepares everything. `-DatabasePassword`, `-DemoPassword`, `-SkipInstall` |
| `start.ps1` | Starts everything. `-Production` |
| `stop.ps1` | Stops what `start.ps1` started. `-KeepDatabase` |
| `migrate.ps1` | Applies database migrations |
| `seed.ps1` | Adds the demo account and samples if they are missing |
| `test.ps1` | Runs all checks. `-E2E` adds the browser tests |

### One part at a time

```powershell
cd api
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8100 --timeout-keep-alive 75
.venv\Scripts\python.exe -m app.worker
cd ..\web
npm run dev -- -p 3100
```

## Docker

```powershell
copy .env.example .env
copy api\.env.example api\.env
```

Fill in the two passwords in `.env`. In `api\.env`, set `SECRET_KEY` to at least 32 random characters, `DEMO_USER_PASSWORD`, and the same database password in `DATABASE_URL`, with special characters URL-encoded (`#` becomes `%23`). Then:

```powershell
docker compose up --build
```

Open <http://localhost:3100>. Containers use their own database, separate from `.local\pgdata`.

> The container files were written but not yet run, because Docker was not available on the development computer. The CI workflow builds both images.

## Emails

With `EMAIL_PROVIDER=console` no email is sent. Links for password reset and email confirmation are saved as text files in `.local\outbox`, and the pages say so.

## Problems

| Message | What to do |
| --- | --- |
| Port is used by another program | Change the port in `.env` |
| Redis is not reachable | Start the Redis service |
| The agent worker is not running | Run `start.ps1`. Details are in `.local\logs\worker.error.log` |
| The AI provider refused the API key | Check `OPENAI_API_KEY`, then restart |
| PostgreSQL programs not found | Set `DEVPILOT_PG_BIN` to the `bin` folder of your installation |

Logs are in `.local\logs`.
