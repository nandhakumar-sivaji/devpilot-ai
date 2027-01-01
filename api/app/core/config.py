"""Application settings, read from the environment and api/.env."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

API_DIR = Path(__file__).resolve().parents[2]
# Tests and containers set DEVPILOT_ENV_FILE to an empty value, so that only real environment variables count.
ENV_FILE = os.environ.get("DEVPILOT_ENV_FILE", str(API_DIR / ".env")) or None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore", env_ignore_empty=True)

    environment: Literal["development", "test", "production"] = "development"
    database_url: SecretStr
    # Replaces the host and port in DATABASE_URL, for example postgres:5432 inside a container network.
    database_host: str = ""
    redis_url: SecretStr = SecretStr("redis://127.0.0.1:6379/3")
    secret_key: SecretStr
    web_url: str = "http://localhost:3100"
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
    outbox_dir: Path = API_DIR.parent / ".local" / "outbox"

    demo_user_email: str = "demo@devpilot.local"
    demo_user_password: SecretStr | None = None

    # Any provider with an OpenAI-compatible Chat Completions API and structured outputs.
    openai_api_key: SecretStr | None = None
    openai_base_url: str = ""
    openai_model: str = "gpt-6.2-sol"
    ai_timeout_seconds: int = Field(120, ge=5, le=600)
    ai_max_retries: int = Field(2, ge=0, le=5)
    ai_max_input_chars: int = Field(120_000, ge=1000)
    ai_max_output_tokens: int = Field(16_000, ge=1000)
    ai_daily_run_limit: int = Field(100, ge=1)
    ai_max_active_runs: int = Field(3, ge=1)
    agent_timeout_seconds: int = Field(300, ge=10, le=1800)
    agent_max_model_calls: int = Field(8, ge=3, le=30)
    agent_max_tool_calls: int = Field(8, ge=0, le=30)

    github_api_url: str = "https://api.github.com"
    github_app_id: str = ""
    github_app_private_key_path: Path | None = None
    github_app_workspaces: str = ""

    otel_endpoint: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    langfuse_public_key: str = ""
    langfuse_secret_key: SecretStr | None = None

    @property
    def github_app_workspace_set(self) -> set[str]:
        return {w.strip().lower() for w in self.github_app_workspaces.split(",") if w.strip()}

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
        if self.github_app_id and not self.github_app_workspace_set:
            problems.append("GITHUB_APP_ID needs GITHUB_APP_WORKSPACES, the workspace ids that may use the app")
        if self.is_production:
            if not self.web_url.startswith("https://"):
                problems.append("WEB_URL must use https in production")
            if self.demo_user_password is not None:
                problems.append("DEMO_USER_PASSWORD must not be set in production")
            if self.email_provider == "console":
                problems.append("EMAIL_PROVIDER=console is for local development only")
        if self.database_host:
            host, _, port = self.database_host.partition(":")
            url = make_url(self.database_url.get_secret_value()).set(host=host, port=int(port or 5432))
            self.database_url = SecretStr(url.render_as_string(hide_password=False))
        if problems:
            raise ValueError("Invalid configuration: " + "; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
