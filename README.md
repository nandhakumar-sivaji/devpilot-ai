<p align="center">
  <img src="web/src/app/icon.svg" width="72" alt="DevPilot AI logo">
</p>

<h1 align="center">DevPilot AI</h1>

<p align="center"><strong>From Requirements to Code. From Code to Deployment.</strong><br>
Six AI engineering assistants, your projects and every result in one workspace.</p>

![The DevPilot AI landing page](docs/images/landing.png)

## Contents

[Overview](#overview) · [Features](#features) · [Screenshots](#screenshots) · [How it works](#how-it-works) · [Architecture](#architecture) · [Tech stack](#tech-stack) · [Project structure](#project-structure) · [Quick start](#quick-start) · [Configuration](#configuration) · [API](#api) · [AI agents](#ai-agents) · [Testing](#testing) · [Security](#security) · [Deployment](#deployment) · [Roadmap](#roadmap) · [Contributing](#contributing) · [License](#license)

## Overview

DevPilot AI is a web application for developers and small teams. It helps with the work around writing code: clarifying a request, planning a system, reviewing, testing, and finding out why something failed.

**The problem it solves.** Requirements stay vague, reviews and tests take hours, and the reason for a failed build hides in a long log. People paste such things into a chat and lose the answer. DevPilot AI gives each task its own assistant, checks the structure of the answer, and saves it in the project it belongs to.

> **Project status.** The application works and is tested on Windows. The automatic tests use a stand-in for the language model, so they do not measure how good a real model's answers are. You need your own API key for the assistants. The Docker files have not been run yet. See the [test report](docs/testing/TEST_REPORT.md) and the [roadmap](#roadmap).

## Features

| Area | What you can do |
| --- | --- |
| **Requirements Analyst** | Turn a description into requirements, user stories, acceptance criteria, tasks and open questions |
| **Architecture Designer** | Get components, API endpoints, database entities, development phases and two Mermaid diagrams |
| **Code Reviewer** | Find possible bugs, security and maintenance problems, with severity, line numbers and a suggested patch |
| **Testing Engineer** | Get unit, integration, edge-case and regression tests as a list and as a test file |
| **Bug Investigator** | See ranked causes with evidence, debugging steps and a proposed fix for an error or stack trace |
| **DevOps Assistant** | Understand CI/CD, Docker, Nginx and AWS failures, with checks that are marked by risk |
| **AI Workspace** | Describe the task in a chat and let the coordinator choose the assistant |
| **Saved results** | Edit, search, copy as Markdown and reopen every result |
| **GitHub** | Read files, issues, pull requests and check results of a repository. Never writes |
| **History and usage** | Follow each step of a run, start a failed one again, and see the tokens used |
| **Workspaces** | Invite members with four roles: owner, admin, member and viewer |
| **Interface** | Black and red theme with a light option, phone layout, keyboard use, and motion that respects the reduced motion setting |

## Screenshots

All pictures show the real application with invented demo data.

| Dashboard | Code review |
| --- | --- |
| ![Dashboard with quick actions, counts and recent activity](docs/images/dashboard.png) | ![A saved code review with a finding, its source line and a suggested patch](docs/images/code-review.png) |
| **Requirements** | **AI Workspace** |
| ![Structured requirements with priorities and user stories](docs/images/requirements.png) | ![The AI Workspace](docs/images/workspace.png) |
| **Projects** | **Log in** |
| ![List of projects](docs/images/projects.png) | ![Login page](docs/images/login.png) |

<details>
<summary>Light theme</summary>

![Dashboard in the light theme](docs/images/dashboard-light.png)

</details>

There is no public demo.

## How it works

1. **Describe.** Write a requirement, or paste code, an error or a log.
2. **Analyze.** The assistant collects the project's details, the chosen files and their structure.
3. **Generate.** It writes a structured result. DevPilot AI checks the structure, the line numbers and the syntax of test code.
4. **Review.** You read, edit and keep or delete the result. Nothing runs on its own.

Without an AI provider, or when it fails, you see the reason. DevPilot AI never shows an invented result.

## Architecture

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

Read more in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md).

## Tech stack

| Layer | Technology |
| --- | --- |
| Website | Next.js 16, React 19, TypeScript, Tailwind CSS 4, shadcn/ui style components on Radix UI, React Bits, Motion, TanStack Query, React Hook Form, Zod, Recharts, Mermaid |
| API | Python 3.13, FastAPI, Pydantic 2, SQLAlchemy 2.1 (async), Alembic |
| Agents | OpenAI SDK, LangGraph, Celery, Tree-sitter, Model Context Protocol, OpenTelemetry, Langfuse, Ragas |
| Data | PostgreSQL, Redis |
| Quality | Pytest, Vitest, Playwright, axe, Ruff, mypy, ESLint, Prettier, GitHub Actions |

What each one does is in [docs/TECH_STACK.md](docs/TECH_STACK.md).

## Project structure

```text
devpilot-ai/
├── web/                    Next.js website
│   ├── src/app/            Pages: (marketing), (auth), (dashboard)
│   ├── src/features/       Code for each area, such as assistants
│   ├── src/components/     Shared interface parts
│   └── tests/              Unit and browser tests
├── api/                    FastAPI backend
│   ├── app/
│   │   ├── api/v1/         Endpoints
│   │   ├── agents/         Prompts, schemas, LangGraph workflow
│   │   ├── integrations/   GitHub client and MCP server
│   │   ├── services/       Accounts, email, agent runs
│   │   ├── repositories/   Queries limited to one workspace
│   │   ├── models/         Database tables
│   │   └── worker.py       Celery worker
│   ├── evals/              Quality checks with a real model
│   ├── migrations/
│   ├── requirements/
│   └── tests/
├── infrastructure/         Dockerfiles, Nginx, database setup
├── scripts/                PowerShell scripts for Windows
├── docs/
├── docker-compose.yml
└── run.bat                Setup and start with a double-click
```

## Quick start

### Prerequisites

| Tool | Version |
| --- | --- |
| [Python](https://www.python.org) | 3.12 or newer |
| [Node.js](https://nodejs.org) | 22.13 or newer |
| [PostgreSQL](https://www.postgresql.org/download/) | 15 or newer. Only its programs are used, and an existing server is left alone |
| Redis | 5 or newer, on port 6379. On Windows, use [Memurai](https://www.memurai.com) or Redis in WSL |

### Windows

```powershell
git clone https://github.com/nandhakumar-sivaji/devpilot-ai.git
cd devpilot-ai
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

`setup.ps1` creates the `.env` files with generated passwords, installs the packages, creates a private PostgreSQL server in `.local\pgdata`, and adds the demo account. `start.ps1` starts everything and checks that each part answers. Stop with `scripts\stop.ps1`.

You can also double-click `run.bat`. It runs the setup the first time, starts everything and opens the website.

| Address | What |
| --- | --- |
| <http://localhost:3100> | Website |
| <http://localhost:3100/dashboard> | Dashboard |
| <http://localhost:8100/docs> | API documentation |

### Demo login, for local development only

The email address and password are `DEMO_USER_EMAIL` and `DEMO_USER_PASSWORD` in `api\.env`. The API refuses to start in production mode while a demo password is set.

### Connect an AI provider

Set `OPENAI_API_KEY` in `api\.env` and restart. Any provider with an OpenAI-compatible API and structured outputs works with `OPENAI_BASE_URL` and `OPENAI_MODEL`.

### PostgreSQL

The scripts use port 5433, so that they do not disturb a PostgreSQL on 5432. The API connects as `devpilot_app`, a user without administrative rights. The scripts need no further setup.

### Start one part at a time

```powershell
# API
cd api
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8100 --timeout-keep-alive 75
# Agent worker, in a second window
.venv\Scripts\python.exe -m app.worker
# Website, in a third window
cd web
npm run dev -- -p 3100
```

Docker and solutions for common problems are in [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md).

## Configuration

| File | Used by |
| --- | --- |
| `.env` | Scripts and Docker Compose: ports and database passwords |
| `api/.env` | API and worker: database, secret key, AI provider, limits, GitHub, email |
| `web/.env.local` | Website: address of the API |

Each one has an `.env.example`. All settings are explained in [docs/ENVIRONMENT_VARIABLES.md](docs/ENVIRONMENT_VARIABLES.md). Git ignores the real files.

## API

The REST API is under `/api/v1`. While it runs in development, <http://localhost:8100/docs> shows every endpoint. An overview is in [docs/API_REFERENCE.md](docs/API_REFERENCE.md).

## AI agents

One LangGraph workflow connects a coordinator, six specialised agents and a check. Each run has limits for time, model calls, tool calls and input size, and its steps and tokens are saved. An MCP server gives two of the agents read-only access to a repository. See [docs/AI_AGENT_ARCHITECTURE.md](docs/AI_AGENT_ARCHITECTURE.md) and [docs/GITHUB_INTEGRATION.md](docs/GITHUB_INTEGRATION.md).

## Testing

```powershell
powershell -ExecutionPolicy Bypass -File scripts\test.ps1 -E2E
```

This runs linters, type checks, API tests, unit tests and browser tests. What they cover is in [docs/TESTING.md](docs/TESTING.md), and the last results are in the [test report](docs/testing/TEST_REPORT.md).

## Security

- Argon2 password hashes, short sessions in HttpOnly cookies, CSRF and origin checks, rate limits
- Every query is limited to one workspace, and roles are checked in the API
- Known formats of keys and passwords are removed from input before it is stored or sent to the AI provider. This does not catch everything
- Agents only suggest. They cannot run code, write to a repository or change infrastructure

An AI review that finds nothing does not show that code is secure. The design and its limits are in [docs/SECURITY.md](docs/SECURITY.md). Report a vulnerability as described in [SECURITY.md](SECURITY.md).

## Deployment

DevPilot AI has not been deployed. Dockerfiles, a Compose file for local use, a checklist and a layout for AWS are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Roadmap

| Item | Status |
| --- | --- |
| Website, accounts, workspaces, projects | Built |
| Six assistants, coordinator, history, usage | Built |
| Read-only GitHub access and MCP tools | Built. Tried with a public repository. Private ones were only tested with a stand-in for GitHub |
| Tracing with OpenTelemetry and Langfuse | Built, not tried with a Langfuse account |
| Docker images and CI | Written, not run yet |
| Running generated tests in an isolated container | Planned |
| Search in project documents with pgvector | Planned |
| Two-factor sign-in, list of active sessions | Planned |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [code of conduct](CODE_OF_CONDUCT.md).

## License

No license has been chosen yet, so all rights are reserved for now. The components in `web/src/components/react-bits/` come from [React Bits](https://reactbits.dev) under the MIT license with the Commons Clause. That license continues to apply to them.
