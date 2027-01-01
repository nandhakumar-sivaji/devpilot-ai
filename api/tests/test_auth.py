import asyncio
import re
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select, update

from app.core.config import Settings, get_settings
from app.models import AuditLog, AuthSession, User
from tests.conftest import PASSWORD, new_browser


async def outbox_token(purpose: str) -> str:
    for path in sorted(get_settings().outbox_dir.glob("*.txt"), reverse=True):
        match = re.search(rf"/{purpose}#token=(\S+)", path.read_text(encoding="utf-8"))
        if match:
            return match.group(1)
    raise AssertionError(f"No {purpose} message in the outbox")


async def test_register_creates_owner_and_hashes_password(signed_up, db):
    ada = await signed_up()
    me = (await ada.get("/auth/me")).json()
    assert me["user"]["email"] == "ada@example.com"
    assert [(o["name"], o["role"]) for o in me["organizations"]] == [("Ada's workspace", "owner")]
    user = await db.scalar(select(User))
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash


async def test_register_rejects_weak_password_and_does_not_echo_it(browser):
    response = await browser.post(
        "/auth/register", json={"full_name": "A", "email": "a@example.com", "password": "short"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "password"
    assert "short" not in response.text


async def test_duplicate_email_is_refused_in_any_case(signed_up, browser):
    await signed_up()
    response = await browser.post(
        "/auth/register", json={"full_name": "B", "email": "ADA@example.com", "password": PASSWORD}
    )
    assert response.status_code == 409


async def test_login_success_and_cookie_flags(signed_up, browser):
    await signed_up()
    response = await browser.post(
        "/auth/login", json={"email": "Ada@Example.com", "password": PASSWORD, "remember": True}
    )
    assert response.status_code == 200
    cookies = {c.split("=")[0]: c for c in response.headers.get_list("set-cookie")}
    assert "HttpOnly" in cookies["dp_access"] and "HttpOnly" in cookies["dp_refresh"]
    assert "HttpOnly" not in cookies["dp_csrf"]
    assert "Path=/api/v1/auth" in cookies["dp_refresh"]
    assert "SameSite=lax" in cookies["dp_access"]


@pytest.mark.parametrize("email", ["ada@example.com", "nobody@example.com"])
async def test_wrong_credentials_look_the_same(signed_up, browser, email):
    await signed_up()
    response = await browser.post("/auth/login", json={"email": email, "password": "wrong-Password-1"})
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "The email or password is incorrect."
    assert "set-cookie" not in response.headers


async def test_login_is_rate_limited(browser):
    body = {"email": "ada@example.com", "password": "wrong-Password-1"}
    codes = [(await browser.post("/auth/login", json=body)).status_code for _ in range(9)]
    assert codes == [401] * 8 + [429]


async def test_disabled_account_cannot_sign_in_or_continue(signed_up, browser, db):
    ada = await signed_up()
    await db.execute(update(User).values(is_active=False))
    await db.commit()
    assert (await ada.get("/auth/me")).status_code == 401
    response = await browser.post("/auth/login", json={"email": "ada@example.com", "password": PASSWORD})
    assert response.status_code == 401


async def test_missing_and_forged_tokens_are_rejected(browser, signed_up):
    assert (await browser.get("/auth/me")).status_code == 401
    ada = await signed_up()
    claims = jwt.decode(ada.cookies["dp_access"], options={"verify_signature": False})
    for key, algorithm in (("another-secret-key-that-is-long-enough", "HS256"), ("", "none")):
        browser.cookies.set("dp_access", jwt.encode(claims, key or None, algorithm=algorithm))
        assert (await browser.get("/auth/me")).status_code == 401
    claims["exp"] = 1
    browser.cookies.set(
        "dp_access", jwt.encode(claims, get_settings().secret_key.get_secret_value(), algorithm="HS256")
    )
    assert (await browser.get("/auth/me")).status_code == 401


async def test_state_changes_need_the_csrf_token(signed_up):
    ada = await signed_up()
    for token in ("", "0" * 64):
        response = await ada.patch("/users/me", json={"full_name": "X"}, headers={"X-CSRF-Token": token})
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "csrf_failed"
    bob = await signed_up("bob")
    response = await ada.patch("/users/me", json={"full_name": "X"}, headers={"X-CSRF-Token": bob.cookies["dp_csrf"]})
    assert response.status_code == 403
    assert (await ada.patch("/users/me", json={"full_name": "Ada L"})).status_code == 200


async def test_requests_from_other_sites_are_refused(browser):
    body = {"email": "ada@example.com", "password": PASSWORD}
    for headers in ({"Origin": "https://evil.example"}, {"Origin": "null"}, {"Sec-Fetch-Site": "cross-site"}):
        response = await browser.post("/auth/login", json=body, headers=headers)
        assert response.json()["error"]["code"] == "origin_rejected"


async def test_refresh_rotates_and_detects_reuse(signed_up, db):
    ada = await signed_up()
    old = ada.cookies["dp_refresh"]
    assert (await ada.post("/auth/refresh")).status_code == 200
    assert ada.cookies["dp_refresh"] != old

    # A second tab with the old cookie, moments later, is fine.
    thief = new_browser()
    thief.cookies.set("dp_refresh", old)
    thief.cookies.set("dp_csrf", ada.cookies["dp_csrf"])
    assert (await thief.post("/auth/refresh")).status_code == 200

    # The same cookie much later is treated as stolen, and ends the session for everyone.
    await db.execute(update(AuthSession).values(rotated_at=datetime.now(UTC) - timedelta(minutes=5)))
    await db.commit()
    late = new_browser()
    late.cookies.set("dp_refresh", old)
    late.cookies.set("dp_csrf", ada.cookies["dp_csrf"])
    assert (await late.post("/auth/refresh")).status_code == 401
    assert (await ada.get("/auth/me")).status_code == 401
    events = set(await db.scalars(select(AuditLog.event)))
    assert "auth.refresh_reuse_detected" in events
    await thief.aclose()
    await late.aclose()


async def test_simultaneous_refreshes_keep_the_session(signed_up):
    ada = await signed_up()
    results = await asyncio.gather(*(ada.post("/auth/refresh") for _ in range(4)))
    assert {r.status_code for r in results} == {200}
    assert (await ada.post("/auth/refresh")).status_code == 200


async def test_logout_ends_the_session_on_the_server(signed_up):
    ada = await signed_up()
    access, refresh = ada.cookies["dp_access"], ada.cookies["dp_refresh"]
    csrf = ada.cookies["dp_csrf"]
    assert (await ada.post("/auth/logout")).status_code == 200
    assert not ada.cookies
    copy = new_browser()
    copy.cookies.set("dp_access", access)
    copy.cookies.set("dp_refresh", refresh)
    copy.cookies.set("dp_csrf", csrf)
    assert (await copy.get("/auth/me")).status_code == 401
    assert (await copy.post("/auth/refresh")).status_code == 401
    await copy.aclose()


async def test_password_reset(signed_up, browser):
    ada = await signed_up()
    known = await browser.post("/auth/forgot-password", json={"email": "ada@example.com"})
    unknown = await browser.post("/auth/forgot-password", json={"email": "nobody@example.com"})
    assert known.json() == unknown.json()
    assert known.json()["delivery"] == "local_outbox"

    token = await outbox_token("reset-password")
    new = "a-new-Password-7"
    assert (await browser.post("/auth/reset-password", json={"token": token, "password": new})).status_code == 200
    assert (await ada.get("/auth/me")).status_code == 401  # Every session has ended.
    again = await browser.post("/auth/reset-password", json={"token": token, "password": new})
    assert again.json()["error"]["code"] == "invalid_token"
    for password, status in ((PASSWORD, 401), (new, 200)):
        response = await browser.post("/auth/login", json={"email": "ada@example.com", "password": password})
        assert response.status_code == status


async def test_email_verification(signed_up, browser):
    ada = await signed_up()
    first = await outbox_token("verify-email")
    assert (await ada.post("/auth/resend-verification")).status_code == 200
    # A new link cancels the earlier one.
    assert (await browser.post("/auth/verify-email", json={"token": first})).status_code == 400
    texts = [p.read_text(encoding="utf-8") for p in get_settings().outbox_dir.glob("*.txt")]
    token = next(t for text in texts for t in re.findall(r"#token=(\S+)", text) if t != first)
    assert (await browser.post("/auth/verify-email", json={"token": token})).status_code == 200
    assert (await ada.get("/auth/me")).json()["user"]["email_verified_at"]


async def test_change_password_signs_out_other_devices(signed_up, browser):
    ada = await signed_up()
    await browser.post("/auth/login", json={"email": "ada@example.com", "password": PASSWORD})
    wrong = await ada.post("/users/me/password", json={"current_password": "nope", "new_password": "another-Pass-9"})
    assert wrong.status_code == 400
    changed = await ada.post(
        "/users/me/password", json={"current_password": PASSWORD, "new_password": "another-Pass-9"}
    )
    assert changed.status_code == 200
    assert (await ada.get("/auth/me")).status_code == 200
    assert (await browser.get("/auth/me")).status_code == 401


def test_production_refuses_unsafe_settings():
    unsafe = {
        "environment": "production",
        "database_url": "postgresql+asyncpg://u:p@db/x",
        "secret_key": "short",
        "web_url": "http://example.com",
        "demo_user_password": "x",
        "email_provider": "console",
    }
    with pytest.raises(ValueError) as error:
        Settings(_env_file=None, **unsafe)
    for name in ("SECRET_KEY", "WEB_URL", "DEMO_USER_PASSWORD", "EMAIL_PROVIDER"):
        assert name in str(error.value)
    safe = unsafe | {
        "secret_key": "x" * 40,
        "web_url": "https://example.com",
        "demo_user_password": None,
        "email_provider": "smtp",
        "smtp_host": "mail.example.com",
        "email_from": "noreply@example.com",
    }
    assert Settings(_env_file=None, **safe).docs_enabled is False


def test_the_database_host_can_be_replaced_without_touching_the_password() -> None:
    settings = Settings(
        database_url="postgresql+asyncpg://app:a%23b@localhost:5433/shop",
        database_host="postgres:5432",
        secret_key="x" * 40,
    )
    assert settings.database_url.get_secret_value() == "postgresql+asyncpg://app:a%23b@postgres:5432/shop"
