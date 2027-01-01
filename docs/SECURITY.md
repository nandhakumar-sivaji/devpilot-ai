# Security design

To report a vulnerability, see [SECURITY.md](../SECURITY.md) in the main folder.

## Accounts and sessions

| Topic | How it works |
| --- | --- |
| Passwords | Argon2id hashes. At least 10 characters. The same answer and a similar duration for unknown and known addresses |
| Access | JWT in an HttpOnly cookie, valid for 15 minutes, checked against the session in the database on every request |
| Renewal | Random refresh token in an HttpOnly cookie. It changes on every use, and only its hash is stored. Using an old one again ends the session |
| Cookies | `SameSite=Lax`, and `Secure` in production. Nothing is kept in localStorage except the theme and the chosen workspace |
| CSRF | A token bound to the session in a header, plus a check of the `Origin` header |
| Guessing | Rate limits by address and by account, in Redis |
| Sign out, password change | Sessions end on the server at once |

## Workspaces

Every query for workspace data filters on the workspace, and the role is read from the database for each request. Tests try to read, change and delete records of another workspace.

| Role | May |
| --- | --- |
| Viewer | Read |
| Member | Also create and edit projects, repositories and results, and start agents |
| Admin | Also manage members, delete projects, remove repositories |
| Owner | Also choose owners. One owner always remains |

Conversations in the AI Workspace are visible only to the person who started them. The results they produce belong to the workspace.

## AI

- Common formats of keys, tokens and passwords are removed from input and from repository files before they are stored or sent. This is a safety net with gaps, so remove secrets yourself.
- Input goes to the AI provider that the installation is set up to use. Its terms apply to your code.
- Agents cannot run code, commands or changes. See [untrusted text](AI_AGENT_ARCHITECTURE.md#untrusted-text).
- An AI review that finds nothing does not show that code is secure.

## Server

- `ENVIRONMENT=production` stops the start without https, with a short secret, with a demo password or without a real email provider.
- Content Security Policy, `nosniff`, frame and referrer headers. Requests over 1 MB are refused.
- Logs contain paths, not query strings, bodies, passwords or tokens.
- The database user of the application has no administrative rights.

## Known limits

- The Content Security Policy allows inline scripts, because Next.js needs them without a nonce for every request.
- There is no two-factor sign-in and no list of active sessions.
- Workspaces are separated by the application's queries and foreign keys. PostgreSQL row-level security is not used.
- The daily limit counts runs, not money. Set a spending limit at the AI provider too.
