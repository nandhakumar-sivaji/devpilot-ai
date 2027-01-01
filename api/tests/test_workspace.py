import uuid

import pytest
from sqlalchemy import func, select

from app.core.redis import get_redis
from app.models import Organization, Project, User
from app.seed import seed
from app.services import runs


async def add_project(client, name="Portal") -> dict:
    response = await client.post("/projects", json={"name": name, "description": "Orders", "tech_stack": "Go"})
    assert response.status_code == 201, response.text
    return response.json()


async def test_project_lifecycle(signed_up, db):
    ada = await signed_up()
    project = await add_project(ada)
    url = f"/projects/{project['id']}"
    assert (await ada.get(url)).json()["name"] == "Portal"
    updated = (await ada.patch(url, json={"name": "Portal 2"})).json()
    assert updated["name"] == "Portal 2" and updated["description"] == "Orders"
    assert updated["updated_at"] > project["updated_at"]
    assert (await ada.patch(url, json={"status": "archived"})).json()["status"] == "archived"
    assert (await ada.get("/projects?status=active")).json()["total"] == 0
    assert (await ada.delete(url)).status_code == 204
    assert (await ada.get(url)).status_code == 404
    assert await db.scalar(select(func.count()).select_from(Project)) == 0
    summaries = [a["summary"] for a in (await ada.get("/activity")).json()["items"]]
    assert summaries == [
        "Deleted project Portal 2",
        "Archived project Portal 2",
        "Updated project Portal 2",
        "Created project Portal",
    ]


async def test_filter_and_pagination(signed_up):
    ada = await signed_up()
    for name in ("Alpha", "Beta", "100% done"):
        await add_project(ada, name)
    page = (await ada.get("/projects?page_size=2&page=2")).json()
    assert (page["total"], len(page["items"])) == (3, 1)
    assert [p["name"] for p in (await ada.get("/projects?q=alp")).json()["items"]] == ["Alpha"]
    # A percent sign is text to look for, not a wildcard.
    assert [p["name"] for p in (await ada.get("/projects?q=%25")).json()["items"]] == ["100% done"]
    assert (await ada.get("/projects?page_size=1000")).status_code == 422


@pytest.mark.parametrize("body", [{"name": "  "}, {}, {"name": "x", "organization_id": str(uuid.uuid4())}])
async def test_invalid_projects_are_refused(signed_up, body):
    ada = await signed_up()
    assert (await ada.post("/projects", json=body)).status_code == 422


async def test_everything_needs_a_session(browser):
    some_id = uuid.uuid4()
    for path in (
        "/projects",
        f"/projects/{some_id}",
        "/repositories",
        "/organizations",
        "/dashboard/overview",
        "/search?q=ab",
        "/activity",
        "/notifications",
        "/agents/runs",
        f"/agents/runs/{some_id}",
    ):
        assert (await browser.get(path)).status_code == 401, path
    assert (await browser.post("/projects", json={"name": "x"})).status_code == 401


async def test_other_workspaces_are_invisible(signed_up):
    ada, eve = await signed_up("ada"), await signed_up("eve")
    project = await add_project(ada)
    repo = (await ada.post("/repositories", json={"full_name": "ada/portal"})).json()
    for method, path in (
        ("GET", f"/projects/{project['id']}"),
        ("PATCH", f"/projects/{project['id']}"),
        ("DELETE", f"/projects/{project['id']}"),
        ("GET", f"/repositories/{repo['id']}"),
        ("DELETE", f"/repositories/{repo['id']}"),
        ("GET", f"/organizations/{ada.org_id}"),
        ("GET", f"/organizations/{ada.org_id}/members"),
        ("PATCH", f"/organizations/{ada.org_id}"),
    ):
        body = {"json": {"name": "stolen"}} if method == "PATCH" else {}
        assert (await eve.request(method, path, **body)).status_code == 404, path
    # Naming the workspace in the header does not help.
    for path in ("/projects", "/dashboard/overview", "/search?q=portal"):
        response = await eve.get(path, headers={"X-Organization-Id": ada.org_id})
        assert response.status_code == 404
    assert (await eve.get("/search?q=portal")).json() == []
    # Neither does attaching your own record to somebody else's project.
    response = await eve.post("/repositories", json={"full_name": "eve/x", "project_id": project["id"]})
    assert response.status_code == 404
    assert (await ada.get(f"/projects/{project['id']}")).json()["name"] == "Portal"


async def test_roles(signed_up):
    ada, bob = await signed_up("ada"), await signed_up("bob")
    members = f"/organizations/{ada.org_id}/members"
    project = await add_project(ada)
    url = f"/projects/{project['id']}"
    bob.headers["X-Organization-Id"] = ada.org_id
    added = await ada.post(members, json={"email": "bob@example.com", "role": "viewer"})
    assert added.status_code == 201
    assert (await ada.post(members, json={"email": "bob@example.com"})).status_code == 409
    assert (await bob.get("/notifications")).json()["items"][0]["title"] == "You joined Ada's workspace"

    # What each role gets for: read, create, delete a project, add a member, make an owner.
    expected = {
        "viewer": [200, 403, 403, 403, 403],
        "member": [200, 201, 403, 403, 403],
        "admin": [200, 201, 404, 404, 403],
    }
    for role, codes in expected.items():
        assert (await ada.patch(f"{members}/{bob.user_id}", json={"role": role})).status_code == 200
        got = [
            (await bob.get(url)).status_code,
            (await bob.post("/projects", json={"name": "n"})).status_code,
            (await bob.delete(f"/projects/{uuid.uuid4()}")).status_code,
            (await bob.post(members, json={"email": "nobody@example.com"})).status_code,
            (await bob.patch(f"{members}/{bob.user_id}", json={"role": "owner"})).status_code,
        ]
        assert got == codes, role
    assert (await bob.delete(f"{members}/{ada.user_id}")).status_code == 403

    assert (await ada.delete(f"{members}/{bob.user_id}")).status_code == 204
    assert (await bob.get(url)).status_code == 404


async def test_the_last_owner_stays(signed_up):
    ada = await signed_up()
    member = f"/organizations/{ada.org_id}/members/{ada.user_id}"
    for response in (await ada.patch(member, json={"role": "member"}), await ada.delete(member)):
        assert response.json()["error"]["code"] == "last_owner"


async def test_repositories(signed_up):
    ada = await signed_up()
    project = await add_project(ada)
    body = {"full_name": "ada/portal", "project_id": project["id"]}
    created = await ada.post("/repositories", json=body)
    assert created.status_code == 201 and created.json()["default_branch"] == "main"
    assert (await ada.post("/repositories", json=body)).status_code == 409
    for bad in ("nope", "a/b/c", "../x", "a b/c"):
        assert (await ada.post("/repositories", json={"full_name": bad})).status_code == 422, bad
    url = f"/repositories/{created.json()['id']}"
    changed = (await ada.patch(url, json={"project_id": None, "default_branch": "dev"})).json()
    assert (changed["project_id"], changed["default_branch"]) == (None, "dev")


async def test_overview_and_search_use_real_data(signed_up):
    ada = await signed_up()
    empty = (await ada.get("/dashboard/overview")).json()
    assert empty["stats"]["projects"] == 0 and len(empty["runs_per_day"]) == 14
    project = await add_project(ada)
    full = (await ada.get("/dashboard/overview")).json()
    assert full["stats"]["projects"] == 1
    assert full["activity"][0]["summary"] == "Created project Portal"
    hit = (await ada.get("/search?q=PORT")).json()[0]
    assert hit["link"] == f"/dashboard/projects/{project['id']}"


async def test_seed_runs_once(db, browser):
    assert await seed(db) is True
    assert await seed(db) is False
    assert await db.scalar(select(func.count()).select_from(User)) == 1
    assert await db.scalar(select(func.count()).select_from(Organization)) == 1
    login = await browser.post("/auth/login", json={"email": "demo@devpilot.local", "password": "seed-only-Password-1"})
    assert login.json()["organizations"][0]["role"] == "owner"
    stats = (await browser.get("/dashboard/overview")).json()["stats"]
    assert stats["projects"] == stats["sample_projects"] == 3


async def test_large_bodies_and_errors(signed_up, browser):
    ada = await signed_up()
    response = await ada.post("/projects", content=b"x" * 1_000_001)
    assert response.status_code == 413
    missing = await browser.get("/nothing")
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "http_error"
    assert missing.headers["x-content-type-options"] == "nosniff"


async def test_health(browser):
    assert (await browser.get("/health/live")).json() == {"status": "ok"}
    for worker in ("offline", "ok"):
        checks = {"database": "ok", "redis": "ok", "worker": worker}
        if worker == "offline":
            await get_redis().delete(runs.WORKER_KEY)
        else:
            await get_redis().set(runs.WORKER_KEY, "1", ex=5)
        assert (await browser.get("/health/ready")).json()["checks"] == checks
