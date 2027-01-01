# Project overview

DevPilot AI brings six engineering assistants into one workspace. Its tagline is *From Requirements to Code. From Code to Deployment.*

## Who it is for

Developers and small teams who want help with the work around writing code: clarifying a request, planning a system, reviewing, testing, and finding out why something failed.

## The problem

| Challenge | What DevPilot AI does |
| --- | --- |
| Unclear requirements | Turns a description into requirements, user stories, acceptance criteria and open questions |
| Slow architecture planning | Proposes components, an API, a database and phases, with diagrams |
| Manual code reviews | Lists possible problems with severity, line numbers and a suggested change |
| Repetitive test writing | Writes test cases and a test file |
| Difficult bug hunts | Ranks likely causes with the evidence for each one |
| Failed builds and deployments | Explains the log and lists checks, each marked with its risk |

## How it works

1. **Describe.** Write a requirement, or paste code, an error or a log.
2. **Analyze.** The coordinator picks the assistant and collects the project's context.
3. **Generate.** The assistant writes a structured result. The API checks its structure and its references.
4. **Review.** You read, edit and keep or delete the result. Nothing runs on its own.

## Principles

- **No invented success.** Without an AI provider, or when it fails, you see the reason and no result.
- **A person decides.** DevPilot AI does not run code or commands, and does not write to repositories or infrastructure.
- **Workspaces are separate.** Every query is limited to one workspace, and roles decide what a member may do.

## Pages

| Address | Content |
| --- | --- |
| `/` | Public website |
| `/docs` | Short user guide |
| `/login`, `/register`, `/forgot-password`, `/reset-password`, `/verify-email` | Accounts |
| `/dashboard` | Overview |
| `/dashboard/workspace` | AI Workspace, a chat with the coordinator |
| `/dashboard/requirements`, `architecture`, `code-review`, `testing`, `bugs`, `devops` | The six assistants and their saved results |
| `/dashboard/projects`, `repositories`, `history`, `settings` | Workspace data |
