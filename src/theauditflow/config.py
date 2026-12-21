"""Typed configuration from the environment.

This module is the one place for the product's display name and base URL: the name is provisional,
so nothing else in code, routes, table names or API fields may carry it. Change `DISPLAY_NAME`
(and `BASE_URL`) in the environment, or the defaults below, to rename the product.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DISPLAY_NAME = "Lantri"
DEFAULT_BASE_URL = "http://localhost:8000"

REPO_ROOT = Path(__file__).resolve().parents[2]


class ConfigError(Exception):
    """Configuration is missing or contradictory; the process must not start."""


class DataMode(StrEnum):
    # Fixed example answers on synthetic documents, until the scan pipeline exists.
    SAMPLE = "sample"


class DataClass(StrEnum):
    SYNTHETIC = "synthetic"
    CUSTOMER = "customer"


class AuthMode(StrEnum):
    # One shared password and a session cookie (the demo default).
    PASSWORD = "password"  # noqa: S105 - enum value, not a secret
    # Behind the cluster's login proxy (OIDC); the proxy passes the signed-in user's e-mail address.
    # Only safe when nothing but the proxy can reach the API (NetworkPolicy in deploy/).
    FORWARDED_USER = "forwarded_user"


class LlmProviderKind(StrEnum):
    FAKE = "fake"
    CLAUDE_CLI = "claude_cli"
    ANTHROPIC = "anthropic"
    BEDROCK = "bedrock"


EU_REGIONS = frozenset(
    {"eu-central-1", "eu-central-2", "eu-west-1", "eu-west-2", "eu-west-3", "eu-north-1", "eu-south-1", "eu-south-2"}
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False, extra="ignore")

    display_name: str = Field(DEFAULT_DISPLAY_NAME, min_length=1, max_length=40)
    base_url: str = DEFAULT_BASE_URL

    auth_mode: AuthMode = AuthMode.PASSWORD
    forwarded_user_header: str = "X-Forwarded-Email"
    # Comma-separated e-mail addresses allowed in forwarded_user mode; empty allows every user the proxy lets in.
    allowed_users: str = ""

    # Shared demo login (design: one shared password, session cookie, one operator bearer token).
    demo_password: SecretStr | None = None
    session_secret: SecretStr | None = None
    api_token: SecretStr | None = None
    session_max_age_seconds: int = 12 * 3600
    cookie_secure: bool = True

    data_mode: DataMode = DataMode.SAMPLE
    data_class: DataClass = DataClass.SYNTHETIC

    llm_provider: LlmProviderKind = LlmProviderKind.FAKE
    llm_region: str | None = None
    # Model id per role. No model id appears in code; these come from the environment only.
    llm_model_claims: str | None = None
    llm_model_summarize: str | None = None
    llm_model_compare: str | None = None
    llm_model_triage: str | None = None
    llm_model_prepare: str | None = None
    # Bedrock entry marked as having no provider-side retention (required for customer data).
    llm_model_no_retention: bool = False

    database_url: SecretStr | None = None

    normpack_dir: Path = REPO_ROOT / "normpacks"
    sample_dir: Path = REPO_ROOT / "eval" / "demo"
    web_dir: Path = REPO_ROOT / "web" / "dist"

    @model_validator(mode="after")
    def _check(self) -> Settings:
        problems = list(startup_problems(self))
        if problems:
            raise ConfigError("; ".join(problems))
        return self

    def allowed_user_set(self) -> frozenset[str]:
        return frozenset(u.strip().lower() for u in self.allowed_users.split(",") if u.strip())

    def model_for(self, role: str) -> str | None:
        value = getattr(self, f"llm_model_{role}", None)
        return value if isinstance(value, str) else None


def startup_problems(s: Settings) -> list[str]:
    out: list[str] = []
    if s.auth_mode is AuthMode.PASSWORD:
        if s.demo_password is None or len(s.demo_password.get_secret_value()) < 12:
            out.append("DEMO_PASSWORD must be set (at least 12 characters)")
        if s.session_secret is None or len(s.session_secret.get_secret_value()) < 32:
            out.append("SESSION_SECRET must be set (at least 32 characters)")
    if s.api_token is not None and len(s.api_token.get_secret_value()) < 32:
        out.append("API_TOKEN, when set, must be at least 32 characters")
    if not s.base_url.startswith(("http://", "https://")):
        out.append("BASE_URL must start with http:// or https://")
    # Provider allowed by data class (llm-provider spec).
    if s.llm_provider in (LlmProviderKind.CLAUDE_CLI, LlmProviderKind.ANTHROPIC) and (
        s.data_class is not DataClass.SYNTHETIC
    ):
        out.append(f"LLM_PROVIDER={s.llm_provider} requires DATA_CLASS=synthetic")
    if s.data_class is DataClass.CUSTOMER:
        if s.llm_provider is not LlmProviderKind.BEDROCK:
            out.append("DATA_CLASS=customer requires LLM_PROVIDER=bedrock")
        elif s.llm_region not in EU_REGIONS:
            out.append("DATA_CLASS=customer requires LLM_REGION inside the EU")
        elif not s.llm_model_no_retention:
            out.append("DATA_CLASS=customer requires a model entry without provider-side retention")
    if s.data_class is DataClass.CUSTOMER and s.data_mode is DataMode.SAMPLE:
        out.append("DATA_MODE=sample shows synthetic data only; it cannot run with DATA_CLASS=customer")
    return out


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
