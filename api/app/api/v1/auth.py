from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Cookie, Header, Response

from app.api.deps import ACCESS_COOKIE, CSRF_COOKIE, REFRESH_COOKIE, ClientIp, CurrentIdentity, Db
from app.core import rate_limit, security
from app.core.config import get_settings
from app.core.errors import Unauthorized
from app.models import User
from app.repositories import users as repo
from app.schemas.auth import (
    EmailMessageOut,
    ForgotPasswordIn,
    LoginIn,
    MembershipOut,
    MeOut,
    MessageOut,
    RegisterIn,
    ResetPasswordIn,
    UserOut,
    VerifyEmailIn,
)
from app.services import auth
from app.services.email import delivery_mode, send_email

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_PATH = "/api/v1/auth"
RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE, include_in_schema=False)]
CsrfHeader = Annotated[str | None, Header(alias="X-CSRF-Token")]


def set_cookies(response: Response, issued: auth.IssuedSession) -> None:
    settings = get_settings()
    # Without "remember me" these are session cookies, which the browser drops when it closes.
    max_age = settings.remember_me_days * 86400 if issued.session.remember else None

    def put(name: str, value: str, path: str = "/", age: int | None = max_age, http_only: bool = True) -> None:
        response.set_cookie(
            name,
            value,
            path=path,
            max_age=age,
            httponly=http_only,
            secure=settings.is_production,
            samesite="lax",
        )

    access = security.create_access_token(issued.user.id, issued.session.id)
    put(ACCESS_COOKIE, access, age=settings.access_token_minutes * 60)
    # Scripts read this one and send it back in a header, which another site cannot do.
    put(CSRF_COOKIE, security.csrf_token(issued.session.id), http_only=False)
    if issued.refresh_token:
        put(REFRESH_COOKIE, issued.refresh_token, path=REFRESH_PATH)


def clear_cookies(response: Response) -> None:
    for name, path in ((ACCESS_COOKIE, "/"), (CSRF_COOKIE, "/"), (REFRESH_COOKIE, REFRESH_PATH)):
        response.delete_cookie(name, path=path, secure=get_settings().is_production, samesite="lax")


async def describe(db: Db, user: User) -> MeOut:
    rows = await repo.memberships(db, user.id)
    return MeOut(
        user=UserOut.model_validate(user),
        organizations=[MembershipOut(id=o.id, name=o.name, role=r, is_demo=o.is_demo) for o, r in rows],
    )


@router.post("/register", status_code=201)
async def register(
    data: RegisterIn, response: Response, tasks: BackgroundTasks, db: Db, ip: ClientIp
) -> MeOut:
    await rate_limit.enforce("register", ip, limit=10, window=3600)
    issued, email = await auth.register(db, data, ip)
    tasks.add_task(send_email, email.to, email.subject, email.body)
    set_cookies(response, issued)
    return await describe(db, issued.user)


@router.post("/login")
async def login(data: LoginIn, response: Response, db: Db, ip: ClientIp) -> MeOut:
    await rate_limit.enforce("login-ip", ip, limit=50, window=900)
    account = f"{ip}|{data.email}"
    await rate_limit.enforce("login", account, limit=8, window=900)
    issued = await auth.login(db, data.email, data.password.get_secret_value(), data.remember, ip)
    await rate_limit.reset("login", account)
    set_cookies(response, issued)
    return await describe(db, issued.user)


@router.post("/refresh")
async def refresh(
    response: Response, db: Db, ip: ClientIp, token: RefreshCookie = None, csrf: CsrfHeader = None
) -> MessageOut:
    await rate_limit.enforce("refresh", ip, limit=120, window=60)
    if not token:
        raise Unauthorized("Sign in to continue.", code="session_expired")
    set_cookies(response, await auth.refresh(db, token, csrf, ip))
    return MessageOut(message="Session refreshed.")


@router.post("/logout")
async def logout(
    response: Response, db: Db, ip: ClientIp, token: RefreshCookie = None, csrf: CsrfHeader = None
) -> MessageOut:
    await auth.logout(db, token, csrf, ip)
    clear_cookies(response)
    return MessageOut(message="You are signed out.")


@router.get("/me")
async def me(identity: CurrentIdentity, db: Db) -> MeOut:
    return await describe(db, identity.user)


@router.post("/forgot-password")
async def forgot_password(
    data: ForgotPasswordIn, tasks: BackgroundTasks, db: Db, ip: ClientIp
) -> EmailMessageOut:
    await rate_limit.enforce("forgot-ip", ip, limit=20, window=3600)
    await rate_limit.enforce("forgot", data.email, limit=5, window=3600)
    email = await auth.request_password_reset(db, data.email, ip)
    if email:
        tasks.add_task(send_email, email.to, email.subject, email.body)
    # The same answer for every address, so this cannot be used to find accounts.
    return EmailMessageOut(
        message="If an account uses this address, a reset link was created for it.", delivery=delivery_mode()
    )


@router.post("/reset-password")
async def reset_password(data: ResetPasswordIn, response: Response, db: Db, ip: ClientIp) -> MessageOut:
    await rate_limit.enforce("reset", ip, limit=20, window=3600)
    await auth.reset_password(db, data.token, data.password.get_secret_value(), ip)
    clear_cookies(response)
    return MessageOut(message="Your password was changed. Sign in with the new one.")


@router.post("/verify-email")
async def verify_email(data: VerifyEmailIn, db: Db, ip: ClientIp) -> MessageOut:
    await rate_limit.enforce("verify", ip, limit=20, window=3600)
    await auth.verify_email(db, data.token)
    return MessageOut(message="Your email address is confirmed.")


@router.post("/resend-verification")
async def resend_verification(identity: CurrentIdentity, tasks: BackgroundTasks, db: Db) -> EmailMessageOut:
    await rate_limit.enforce("resend", str(identity.user.id), limit=5, window=3600)
    email = await auth.verification_email(db, identity.user)
    await db.commit()
    tasks.add_task(send_email, email.to, email.subject, email.body)
    return EmailMessageOut(message="A new confirmation link was created.", delivery=delivery_mode())
