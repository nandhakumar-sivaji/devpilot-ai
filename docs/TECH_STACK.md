# Technology

## Website

| Technology | Use |
| --- | --- |
| Next.js 16 (App Router), React 19, TypeScript | Pages and interface |
| Tailwind CSS 4 | Styling. All colours and fonts are tokens in `web/src/styles/globals.css` |
| Radix UI with components in the style of shadcn/ui | Dialogs, menus, labels |
| React Bits, Motion | Text effects, dot background, logo strip. See [the licence note](#react-bits) |
| Lucide | Icons |
| TanStack Query | Loading, caching and refreshing API data |
| React Hook Form, Zod | Forms and checks |
| Recharts | The activity chart. Loaded only on the overview |
| Mermaid | Architecture diagrams. Loaded only on their pages |
| Sonner, next-themes | Messages, light and dark theme |

## API and agents

| Technology | Use |
| --- | --- |
| Python 3.13, FastAPI, Pydantic | API, validation, OpenAPI documentation |
| SQLAlchemy 2.1 (async), asyncpg, Alembic | Database access and migrations |
| PostgreSQL, Redis | Data. Queue, rate limits and the worker's sign of life |
| Celery | Runs agents outside of web requests |
| OpenAI SDK | Any provider with an OpenAI-compatible Chat Completions API |
| LangGraph | The workflow of coordinator, context, specialist and check |
| Tree-sitter | Structure and syntax of Python, JavaScript, TypeScript, Java and Go |
| MCP Python SDK | Read-only repository tools |
| OpenTelemetry | Optional traces to any OTLP collector, and to Langfuse |
| Ragas | Optional evaluation of agent answers, see [AI_AGENT_ARCHITECTURE.md](AI_AGENT_ARCHITECTURE.md#evaluation) |
| argon2-cffi, PyJWT | Password hashes, short-lived access tokens |

## Quality

Pytest, Vitest, React Testing Library, Playwright, axe, Ruff, mypy, ESLint, Prettier, pip-audit, npm audit.

## React Bits

`web/src/components/react-bits/` holds copies of components from [React Bits](https://reactbits.dev). Their licence is MIT with the Commons Clause. You may use them inside a website, also a commercial one, and must keep the notice. You may not sell or redistribute the components on their own. A licence that you choose for DevPilot AI does not cover this folder.
