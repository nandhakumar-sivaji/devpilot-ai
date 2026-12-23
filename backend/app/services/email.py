"""Email delivery. The console provider writes a file and never claims that anything was sent."""

import asyncio
import logging
import smtplib
from datetime import UTC, datetime
from email.message import EmailMessage
from typing import Literal
from uuid import uuid4

from app.core.config import get_settings

logger = logging.getLogger("devpilot.email")


def delivery_mode() -> Literal["email", "local_outbox"]:
    return "email" if get_settings().email_provider == "smtp" else "local_outbox"


def _send(to: str, subject: str, body: str) -> None:
    settings = get_settings()
    message = EmailMessage()
    message["To"], message["Subject"] = to, subject
    message["From"] = settings.email_from or "devpilot@localhost"
    message.set_content(body)
    if settings.email_provider == "console":
        settings.outbox_dir.mkdir(parents=True, exist_ok=True)
        path = settings.outbox_dir / f"{datetime.now(UTC):%Y%m%d-%H%M%S}-{uuid4().hex[:6]}.txt"
        path.write_text(f"To: {to}\nSubject: {subject}\n\n{body}\n", encoding="utf-8")
        logger.info("Local mode: no email sent. Message saved to %s", path.name)
        return
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        smtp.starttls()
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
        smtp.send_message(message)


async def send_email(to: str, subject: str, body: str) -> None:
    """Runs after the response, so a failure is logged and does not reveal whether an account exists."""
    try:
        await asyncio.to_thread(_send, to, subject, body)
    except (OSError, smtplib.SMTPException):
        logger.exception("Email delivery failed")
