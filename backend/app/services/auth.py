"""Registration, sign-in, session rotation and account recovery."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.config import get_settings
from app.core.errors import AppError, Conflict, Unauthorized
from app.models import AuthSession, EmailToken, Organization, OrganizationMember, User
from app.repositories import users as repo
from app.schemas.auth import RegisterIn
from app.services.logs import audit

# Two tabs can refresh with the same token at once. Later reuse means that the token was stolen.
ROTATION_GRACE = timedelta(seconds=20)


@dataclass
class IssuedSession:
    user: User
    session: AuthSession
    refresh_token: str | None  # None keeps the cookie that the browser already has.


@dataclass
class OutgoingEmail:
    to: str
    subject: str
    body: str


def _now() -> datetime:
    return datetime.now(UTC)


async def _open_session(db: AsyncSession, user: User, remember: bool) -> IssuedSession:
    settings = get_settings()
    lifetime = (
        timedelta(days=settings.remember_me_days) if remember else timedelta(hours=settings.session_hours)
    )
    token = security.new_token()
    session = AuthSession(
        user_id=user.id, token_hash=security.hash_token(token), expires_at=_now() + lifetime, remember=remember
    )
    db.add(session)
    user.last_login_at = _now()
    await db.flush()
    return IssuedSession(user, session, token)


async def _email_link(
    db: AsyncSession, user: User, purpose: str, path: str, lifetime: timedelta
) -> str:
    await repo.cancel_email_tokens(db, user.id, purpose, _now())
    token = security.new_token()
    db.add(
        EmailToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=security.hash_token(token),
            expires_at=_now() + lifetime,
        )
    )
    # In the fragment, so the token never reaches server logs or the Referer header.
    return f"{get_settings().frontend_url}{path}#token={token}"


async def verification_email(db: AsyncSession, user: User) -> OutgoingEmail:
    link = await _email_link(db, user, "verify", "/verify-email", timedelta(hours=24))
    return OutgoingEmail(
        user.email,
        "Confirm your email for DevPilot AI",
        f"Hello {user.full_name},\n\nConfirm your email address by opening this link within 24 hours:\n{link}\n",
    )


async def register(db: AsyncSession, data: RegisterIn, ip: str) -> tuple[IssuedSession, OutgoingEmail]:
    user = User(
        email=data.email,
        full_name=data.full_name,
        password_hash=security.hash_password(data.password.get_secret_value()),
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise Conflict("An account with this email already exists.", code="email_taken") from exc
    first_name = data.full_name.split()[0]
    organization = Organization(name=data.organization_name or f"{first_name}'s workspace"[:120])
    db.add(organization)
    await db.flush()
    db.add(OrganizationMember(organization_id=organization.id, user_id=user.id, role="owner"))
    audit(db, "auth.register", user_id=user.id, organization_id=organization.id, ip=ip)
    issued = await _open_session(db, user, remember=False)
    email = await verification_email(db, user)
    await db.commit()
    return issued, email


async def login(db: AsyncSession, email: str, password: str, remember: bool, ip: str) -> IssuedSession:
    user = await repo.by_email(db, email)
    valid = security.verify_password(password, user.password_hash if user else None)
    if user is None or not valid or not user.is_active:
        audit(db, "auth.login_failed", user_id=user.id if user else None, ip=ip)
        await db.commit()
        raise Unauthorized("The email or password is incorrect.", code="invalid_credentials")
    if security.needs_rehash(user.password_hash):
        user.password_hash = security.hash_password(password)
    issued = await _open_session(db, user, remember)
    audit(db, "auth.login", user_id=user.id, ip=ip)
    await db.commit()
    return issued


async def refresh(db: AsyncSession, token: str, csrf: str | None, ip: str) -> IssuedSession:
    now = _now()
    token_hash = security.hash_token(token)
    session = await repo.session_by_refresh_hash(db, token_hash)
    if session is None or session.revoked_at or session.expires_at <= now:
        raise Unauthorized("Your session has ended. Sign in again.", code="session_expired")
    if not security.csrf_matches(session.id, csrf):
        raise AppError("The request could not be verified. Reload the page.", code="csrf_failed")
    user = await db.get(User, session.user_id)
    if user is None or not user.is_active:
        raise Unauthorized("Your session has ended. Sign in again.", code="session_expired")
    if session.token_hash != token_hash:
        if session.rotated_at and now - session.rotated_at <= ROTATION_GRACE:
            return IssuedSession(user, session, None)
        session.revoked_at = now
        audit(db, "auth.refresh_reuse_detected", user_id=user.id, ip=ip)
        await db.commit()
        raise Unauthorized("Your session has ended. Sign in again.", code="session_expired")
    new = security.new_token()
    session.previous_token_hash, session.token_hash = session.token_hash, security.hash_token(new)
    session.rotated_at = now
    await db.commit()
    return IssuedSession(user, session, new)


async def logout(db: AsyncSession, token: str | None, csrf: str | None, ip: str) -> None:
    session = await repo.session_by_refresh_hash(db, security.hash_token(token)) if token else None
    if session is None or session.revoked_at:
        return
    if not security.csrf_matches(session.id, csrf):
        raise AppError("The request could not be verified. Reload the page.", code="csrf_failed")
    session.revoked_at = _now()
    audit(db, "auth.logout", user_id=session.user_id, ip=ip)
    await db.commit()


async def request_password_reset(db: AsyncSession, email: str, ip: str) -> OutgoingEmail | None:
    user = await repo.by_email(db, email)
    if user is None or not user.is_active:
        return None
    link = await _email_link(db, user, "reset", "/reset-password", timedelta(hours=1))
    audit(db, "auth.password_reset_requested", user_id=user.id, ip=ip)
    await db.commit()
    return OutgoingEmail(
        user.email,
        "Reset your DevPilot AI password",
        f"Hello {user.full_name},\n\nChoose a new password by opening this link within one hour:\n{link}\n\n"
        "If you did not ask for this, you can ignore this message.\n",
    )


async def reset_password(db: AsyncSession, token: str, password: str, ip: str) -> None:
    now = _now()
    record = await repo.usable_email_token(db, "reset", security.hash_token(token), now)
    user = await db.get(User, record.user_id) if record else None
    if record is None or user is None or not user.is_active:
        raise AppError("This reset link is invalid or has expired. Ask for a new one.", code="invalid_token")
    record.used_at = now
    user.password_hash = security.hash_password(password)
    user.email_verified_at = user.email_verified_at or now
    await repo.revoke_sessions(db, user.id, now)
    audit(db, "auth.password_reset", user_id=user.id, ip=ip)
    await db.commit()


async def verify_email(db: AsyncSession, token: str) -> None:
    now = _now()
    record = await repo.usable_email_token(db, "verify", security.hash_token(token), now)
    user = await db.get(User, record.user_id) if record else None
    if record is None or user is None:
        raise AppError(
            "This confirmation link is invalid or has expired. Ask for a new one.", code="invalid_token"
        )
    record.used_at = now
    user.email_verified_at = user.email_verified_at or now
    await db.commit()


async def change_password(
    db: AsyncSession, user: User, session_id: uuid.UUID, current: str, new: str, ip: str
) -> None:
    if not security.verify_password(current, user.password_hash):
        raise AppError("Your current password is incorrect.", code="invalid_credentials")
    user.password_hash = security.hash_password(new)
    await repo.revoke_sessions(db, user.id, _now(), keep=session_id)
    audit(db, "auth.password_changed", user_id=user.id, ip=ip)
    await db.commit()
