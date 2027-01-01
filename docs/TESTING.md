# Testing

Run everything:

```powershell
scripts\test.ps1 -E2E
```

| Check | Folder | Command |
| --- | --- | --- |
| API lint, format | `api` | `.venv\Scripts\python.exe -m ruff check .` and `ruff format --check .` |
| API types | `api` | `.venv\Scripts\python.exe -m mypy` |
| API tests | `api` | `.venv\Scripts\python.exe -m pytest` |
| Models match migrations | `api` | `.venv\Scripts\python.exe -m alembic check` |
| Web lint, types, format | `web` | `npm run lint`, `npm run typecheck`, `npm run format:check` |
| Web unit tests | `web` | `npm test` |
| Browser tests | `web` | `npm run e2e` |
| Known vulnerabilities | both | `pip-audit -r requirements\base.txt`, `npm audit --omit=dev` |

## What is real and what is replaced

| | API tests | Browser tests |
| --- | --- | --- |
| Database | Real, `devpilot_db_test` | Real, `devpilot_db_test` |
| Redis | Real, database 4 | Real, database 4 |
| Queue and worker | Runs are executed directly | Real Celery worker |
| Agents, checks, MCP | Real | Real |
| AI provider | Replaced | Replaced |
| GitHub | Replaced | Not used |

The stand-in for the AI provider is `api/tests/ai_stub.py`. It speaks the provider's protocol and returns fixed answers that start with "Test provider answer." So the tests prove that requests, checks, storage and pages work. They do not prove that a real model gives good answers. Use the [evaluation](AI_AGENT_ARCHITECTURE.md#evaluation) for that.

The browser tests build the website and start their own copies on ports 3110, 8110 and 8111. They need Google Chrome. They follow complete journeys, fail on errors in the browser console, and check pages with axe in both themes. Your development data is not touched.

Results of the last full run are in [testing/TEST_REPORT.md](testing/TEST_REPORT.md).
