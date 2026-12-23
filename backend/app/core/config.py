"""Application settings, read from the environment and backend/.env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore", env_ignore_empty=True)

    environment: Literal["development", "test", "production"] = "development"
    database_url: SecretStr
    redis_url: SecretStr = SecretStr("redis://localhost:6379/3")
    secret_key: SecretStr
    frontend_url: str = "http://localhost:3100"
    enable_api_docs: bool | None = None
    trusted_proxies: str = "127.0.0.1,::1"

    access_token_minutes: int = 15
    session_hours: int = 12
    remember_me_days: int = 30

    email_provider: Literal["console", "smtp"] = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    email_from: str = ""
    outbox_dir: Path = BACKEND_DIR.parent / ".local" / "outbox"

    demo_user_email: str = "demo@devpilot.local"
    demo_user_password: SecretStr | None = None

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def docs_enabled(self) -> bool:
        return not self.is_production if self.enable_api_docs is None else self.enable_api_docs

    @property
    def trusted_proxy_set(self) -> set[str]:
        return {p.strip() for p in self.trusted_proxies.split(",") if p.strip()}

    @model_validator(mode="after")
    def check_security(self) -> "Settings":
        problems = []
        if len(self.secret_key.get_secret_value()) < 32:
            problems.append("SECRET_KEY must be at least 32 characters")
        if "CHANGE_ME" in self.database_url.get_secret_value():
            problems.append("DATABASE_URL still contains the CHANGE_ME placeholder")
        if self.email_provider == "smtp" and not (self.smtp_host and self.email_from):
            problems.append("EMAIL_PROVIDER=smtp needs SMTP_HOST and EMAIL_FROM")
        if self.is_production:
            if not self.frontend_url.startswith("https://"):
                problems.append("FRONTEND_URL must use https in production")
            if self.demo_user_password is not None:
                problems.append("DEMO_USER_PASSWORD must not be set in production")
            if self.email_provider == "console":
                problems.append("EMAIL_PROVIDER=console is for local development only")
        if problems:
            raise ValueError("Invalid configuration: " + "; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
