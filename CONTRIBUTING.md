# Contributing

Thank you for helping to improve DevPilot AI.

## Before you start

- For a bug, open an issue with the steps to repeat it, what you expected and what happened.
- For a larger change, open an issue first so we can agree on the approach.
- Report security problems privately. See [SECURITY.md](SECURITY.md).

## Set up

Follow [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md).

## Make a change

1. Create a branch from `main`.
2. Keep the change small and about one thing.
3. Add or update tests. A bug fix needs a test that fails without the fix.
4. Run `scripts\test.ps1 -E2E`.
5. Update the documentation when behaviour, settings or endpoints change.
6. Open a pull request that says what changed and why. Add screenshots for interface changes.

## Rules for the code

- Queries for workspace data go through `api/app/repositories/tenant.py`, and every new record type needs a test with a second workspace.
- Roles are checked in the API. Hiding a button is not protection.
- Agents only suggest. Do not add a tool that writes, runs code or changes infrastructure without a discussion first.
- Never show an invented AI result. When something is missing or fails, say so.
- Colours and fonts come from the tokens in `web/src/styles/globals.css`.
- Text in the interface is short and plain.
- Never commit `.env` files, real customer data or credentials.
