# GitHub integration

DevPilot AI reads repositories. It never writes to them.

| Assistant | What it reads |
| --- | --- |
| Code Reviewer, Testing Engineer | The files you choose, at most five |
| Bug Investigator, DevOps Assistant | Files, issues, pull requests and check results that the agent looks up with read-only tools |

## Public repositories

They need no setup. Add `owner/name` on the Repositories page and press **Check Access**. GitHub allows 60 requests an hour without credentials.

## Private repositories

Private repositories need a GitHub App that you create and control.

1. On GitHub, open **Settings > Developer settings > GitHub Apps > New GitHub App**. Turn the webhook off.
2. Give these repository permissions, all **Read-only**: Contents, Issues, Pull requests, Checks. Metadata is included.
3. Create a private key and save the file outside of this repository.
4. Install the app on the repositories you want to use, not on all of them.
5. Set in `api/.env`:

   ```ini
   GITHUB_APP_ID=123456
   GITHUB_APP_PRIVATE_KEY_PATH=C:\keys\devpilot.pem
   GITHUB_APP_WORKSPACES=<workspace id from the Settings page>
   ```

6. Restart.

> **Why the workspace list matters.** The app belongs to the whole installation of DevPilot AI. Every workspace in `GITHUB_APP_WORKSPACES` can read every repository where the app is installed. List only workspaces whose members may all see that code. Other workspaces can read public repositories only.

For each run, DevPilot AI asks GitHub for a token that lasts one hour, covers one repository and has the read permissions above.

## Not available

There is no sign-in with GitHub, no webhook, and no comment or commit on GitHub.
