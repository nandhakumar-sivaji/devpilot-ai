# Test report

Last full run: 23 December 2026, on Windows 11 with Python 3.13.3, Node.js 22.13.1, PostgreSQL 19 and Redis 5.0.14.

**All 131 automatic tests passed: 78 API tests, 33 unit tests and 20 browser tests.** The language model was replaced by a stand-in, so these results do not say how good the answers of a real model are. See [what is real and what is replaced](../TESTING.md#what-is-real-and-what-is-replaced).

## Last full run

Command: `scripts\test.ps1 -E2E`

| Check | Command | Result |
| --- | --- | --- |
| API lint | `ruff check .` | Passed |
| API format | `ruff format --check .` | Passed |
| API types | `mypy` | Passed |
| API tests | `pytest` | 78 passed |
| Models match migrations | `alembic check` | Passed |
| Web lint | `npm run lint` | Passed |
| Web types | `npm run typecheck` | Passed |
| Web format | `npm run format:check` | Passed |
| Web unit tests | `npm test` | 33 passed |
| Browser tests | `npm run e2e` | 20 passed |

The browser tests build the website for production first.

## Required end-to-end areas

| Area | Covered by | Result |
| --- | --- | --- |
| Landing page: text, navigation, buttons, footer, phone width | `core.spec.ts` | Passed |
| Login: empty form, wrong password, right password, redirect, sign out | `core.spec.ts` | Passed |
| Dashboard: user, workspace, numbers, navigation | `core.spec.ts` | Passed |
| Requirements Analyst: submit, structured result, edit, save, reload, delete | `assistants.spec.ts` | Passed |
| Code Reviewer: findings, severity, source lines, provider failure | `assistants.spec.ts`, `test_agents.py` | Passed |
| Testing Engineer: result and saving | `assistants.spec.ts` | Passed |
| Bug Investigator: causes and saving | `assistants.spec.ts` | Passed |
| Architecture and DevOps: result, saving, diagrams | `assistants.spec.ts` | Passed |
| Database: create, change, read, archive, delete | `core.spec.ts`, `test_workspace.py` | Passed |
| Authorization: no session, invalid tokens, roles, other workspaces | `test_auth.py`, `test_workspace.py`, `test_agents.py` | Passed |
| Whole journey: home, login, AI Workspace, saved result, history, sign out | `assistants.spec.ts` | Passed |
| Accessibility of 17 pages with axe, dark and light | `accessibility.spec.ts` | Passed |
| Production build of the website | `scripts\start.ps1 -Production` | Passed |
| Build of the container images | `docker build` | **Not run**, Docker was not available |

## Checks by hand

| Check | Result |
| --- | --- |
| `scripts\start.ps1 -Production` and `stop.ps1` | Database, API, worker and website start, answer and stop |
| Known vulnerabilities: `npm audit`, `pip-audit -r requirements\base.txt` | None found |
| Secrets in source, documentation, logs and the website build | None found. The only matches are search patterns and an invented key in a test |
| Browser console | No unexpected errors. Every browser test fails on one |
| MCP server as a separate program, with the public repository `octocat/Hello-World` | Reads the repository, and reports a missing file |
| Traces to a local receiver, at the general and the Langfuse address | Received |
| Evaluation, `evals.answers` and `evals\score.py`, with a stand-in for the model and the judge | Both steps run to the end. This checks the scripts, not the quality of answers |

## Failures found on the way

| Test | Failure | Fix | Retest |
| --- | --- | --- | --- |
| Browser tests, start | The API was not ready after 90 seconds on a busy computer | Longer limit | Passed |
| Sign-in, dashboard and projects in the browser | Links to assistant pages that did not exist yet gave 404 | Pages built | Passed |
| All assistants in the browser | The Celery worker stopped at once with Redis 5: `ZADD GT` needs Redis 6.2 | One start command, `python -m app.worker`, without the feature that needs it | Passed |
| A review of a missing repository file | The clear message was replaced by "Something went wrong" | Errors now leave the MCP client unchanged. Test added for provider errors | Passed |
| Sign out in the browser | Background requests for dashboard pages gave 404 in the console | They get an empty answer, and the page load is redirected | Passed |
| One assistant in the browser | 500 from the website, because the API closed an idle connection at the moment it was used | The API keeps connections open for longer | Passed |
| Provider failure in the browser | The test matched two places on the page | More exact test | Passed |
| `test_health` | Expected the answer from before the worker existed, later depended on the test order | Test corrected | Passed |
| Dashboard activity in the browser | Depended on the test order | Test corrected | Passed |

## Not tested

- Answers of a real language model, because no API key was available
- Docker images, Docker Compose, Nginx and the GitHub Actions workflow
- Private repositories with a real GitHub App, and a real Langfuse account
- Sending email over SMTP
- Browsers other than Chrome, and load with many users
