"""Read-only GitHub access.

Public repositories are read without credentials. Private ones need the GitHub App, and only the workspaces
listed in GITHUB_APP_WORKSPACES may use it. Without that list, any workspace on this server could read every
repository where the app is installed.
"""

import base64
import time
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
import jwt

from app.core.config import get_settings

MAX_FILE_BYTES = 200_000
MAX_TREE = 3000
# The smallest set that the six tools need. Every permission is read-only.
PERMISSIONS = {
    "metadata": "read",
    "contents": "read",
    "issues": "read",
    "pull_requests": "read",
    "checks": "read",
}


class GitHubError(Exception):
    """The message is safe to show."""


class GitHubRepository:
    """One repository. The name comes from the workspace's record, never from a language model."""

    def __init__(self, full_name: str, default_branch: str = "", workspace_id: uuid.UUID | None = None) -> None:
        settings = get_settings()
        self.full_name = full_name
        self.default_branch = default_branch
        self.use_app = bool(
            settings.github_app_id
            and settings.github_app_private_key_path
            and str(workspace_id) in settings.github_app_workspace_set
        )
        self._authorized = False
        self.client = httpx.AsyncClient(
            base_url=settings.github_api_url,
            timeout=20,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "repository-reader",
            },
        )

    async def __aenter__(self) -> "GitHubRepository":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def _authorize(self) -> None:
        """Gets a one-hour token that is limited to this repository and to read permissions."""
        if self._authorized or not self.use_app:
            return
        app_token = _app_token()
        headers = {"Authorization": f"Bearer {app_token}"}
        installation = await self._send("GET", f"/repos/{self.full_name}/installation", headers=headers)
        if installation.status_code == 404:
            # The app is not installed there, so this is at most a public repository.
            self._authorized = True
            return
        self._check(installation)
        issued = await self._send(
            "POST",
            f"/app/installations/{installation.json()['id']}/access_tokens",
            headers=headers,
            json={"repositories": [self.full_name.split("/")[1]], "permissions": PERMISSIONS},
        )
        self._check(issued)
        self.client.headers["Authorization"] = f"Bearer {issued.json()['token']}"
        self._authorized = True

    async def _send(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            return await self.client.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise GitHubError("GitHub could not be reached. Try again shortly.") from exc

    @staticmethod
    def _check(response: httpx.Response) -> None:
        if response.is_success:
            return
        if response.status_code in (403, 429) and response.headers.get("x-ratelimit-remaining") == "0":
            raise GitHubError("GitHub's hourly request limit is used up. Try again later.")
        messages = {
            301: "This repository was renamed. Add it again with its new name.",
            401: "GitHub refused the app's credentials. Check the server settings.",
            403: "The GitHub App does not have permission to read this.",
            404: "GitHub did not find this. It may be private, or the name may be wrong.",
            409: "This repository is empty.",
        }
        raise GitHubError(messages.get(response.status_code, "GitHub returned an error. Try again shortly."))

    async def get(self, path: str, **params: Any) -> Any:
        await self._authorize()
        response = await self._send("GET", f"/repos/{self.full_name}{path}", params=params)
        self._check(response)
        return response.json()

    async def info(self) -> dict[str, Any]:
        data = await self.get("")
        return {
            "full_name": data["full_name"],
            "description": data.get("description") or "",
            "private": data["private"],
            "default_branch": data["default_branch"],
            "language": data.get("language"),
            "open_issues_and_pull_requests": data.get("open_issues_count", 0),
            "archived": data.get("archived", False),
        }

    async def files(self, folder: str = "", ref: str = "") -> dict[str, Any]:
        ref = ref or self.default_branch or "HEAD"
        data = await self.get(f"/git/trees/{quote(ref, safe='')}", recursive="1")
        prefix = f"{folder.strip('/')}/" if folder.strip("/") else ""
        paths = [e["path"] for e in data["tree"] if e["type"] == "blob" and e["path"].startswith(prefix)]
        return {"paths": paths[:MAX_TREE], "truncated": data.get("truncated", False) or len(paths) > MAX_TREE}

    async def read(self, path: str, ref: str = "") -> str:
        path = path.strip().replace("\\", "/").strip("/")
        if not path or any(part in ("", ".", "..") for part in path.split("/")):
            raise GitHubError("This file path is not valid.")
        params = {"ref": ref or self.default_branch} if ref or self.default_branch else {}
        data = await self.get(f"/contents/{quote(path)}", **params)
        if isinstance(data, list) or data.get("type") != "file":
            raise GitHubError(f"{path} is not a file.")
        if data.get("size", 0) > MAX_FILE_BYTES or data.get("encoding") != "base64":
            raise GitHubError(f"{path} is too large to read.")
        content = base64.b64decode(data["content"])
        if b"\0" in content:
            raise GitHubError(f"{path} is not a text file.")
        return content.decode("utf-8", errors="replace")

    async def pull_requests(self, number: int | None = None) -> Any:
        if number is None:
            return [_ticket(p) for p in await self.get("/pulls", state="open", per_page=20)]
        pull = await self.get(f"/pulls/{number}")
        changed = await self.get(f"/pulls/{number}/files", per_page=50)
        return _ticket(pull) | {
            "body": (pull.get("body") or "")[:4000],
            "source": pull["head"]["ref"],
            "target": pull["base"]["ref"],
            "merged": pull.get("merged", False),
            "files": [
                {
                    "path": f["filename"],
                    "status": f["status"],
                    "additions": f["additions"],
                    "deletions": f["deletions"],
                    "patch": (f.get("patch") or "")[:3000],
                }
                for f in changed
            ],
        }

    async def issues(self, number: int | None = None) -> Any:
        if number is None:
            listed = await self.get("/issues", state="open", per_page=30)
            return [_ticket(i) for i in listed if "pull_request" not in i]
        issue = await self.get(f"/issues/{number}")
        return _ticket(issue) | {"body": (issue.get("body") or "")[:6000]}

    async def test_results(self, ref: str = "") -> list[dict[str, Any]]:
        ref = ref or self.default_branch or "HEAD"
        data = await self.get(f"/commits/{quote(ref, safe='')}/check-runs", per_page=50)
        return [
            {
                "name": run["name"],
                "status": run["status"],
                "conclusion": run["conclusion"],
                "summary": ((run.get("output") or {}).get("summary") or "")[:2000],
            }
            for run in data["check_runs"]
        ]


def _app_token() -> str:
    """Signs the short-lived token that identifies the GitHub App."""
    settings = get_settings()
    try:
        key = Path(settings.github_app_private_key_path or "").read_text()
        now = int(time.time())
        claims = {"iat": now - 60, "exp": now + 540, "iss": settings.github_app_id}
        return jwt.encode(claims, key, algorithm="RS256")
    except (OSError, ValueError, jwt.PyJWTError) as exc:
        raise GitHubError("The GitHub App private key could not be read. Check the server settings.") from exc


def _ticket(item: dict[str, Any]) -> dict[str, Any]:
    return {"number": item["number"], "title": item["title"], "state": item["state"]}
