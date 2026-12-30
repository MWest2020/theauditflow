"""Typed configuration from the environment.

This module is the one place for the product's display name and base URL: the name is provisional,
so nothing else in code, routes, table names or API fields may carry it. Change `DISPLAY_NAME`
(and `BASE_URL`) in the environment, or the defaults below, to rename the product.
"""

from __future__ import annotations

import re
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

if TYPE_CHECKING:
    from theauditflow.plans import Plan

DEFAULT_DISPLAY_NAME = "Lantri"
DEFAULT_BASE_URL = "http://localhost:8000"

REPO_ROOT = Path(__file__).resolve().parents[2]


class ConfigError(Exception):
    """Configuration is missing or contradictory; the process must not start."""


class DataMode(StrEnum):
    # Fixed example answers on synthetic documents (the gold set of the evaluation).
    SAMPLE = "sample"
    # Results of the scan pipeline, stored in PostgreSQL.
    SCAN = "scan"


class DataClass(StrEnum):
    SYNTHETIC = "synthetic"
    CUSTOMER = "customer"


class AuthMode(StrEnum):
    # One shared password and a session cookie: local development only; the user is "demo".
    PASSWORD = "password"  # noqa: S105 - enum value, not a secret
    # OIDC: the login proxy in front (oauth2-proxy) does the code flow with PKCE and passes the ID token
    # as `Authorization: Bearer`; the API verifies it against the issuer's keys and reads the user from it.
    OIDC = "oidc"


class LlmProviderKind(StrEnum):
    FAKE = "fake"
    CLAUDE_CLI = "claude_cli"
    ANTHROPIC = "anthropic"
    BEDROCK = "bedrock"


EU_REGIONS = frozenset(
    {"eu-central-1", "eu-central-2", "eu-west-1", "eu-west-2", "eu-west-3", "eu-north-1", "eu-south-1", "eu-south-2"}
)


# --- document sources ---------------------------------------------------------------------------
# Connectors receive these typed objects; they never read the environment themselves.

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
# A Service in the same Kubernetes cluster: traffic stays on the pod network, behind NetworkPolicies.
CLUSTER_SUFFIXES = (".svc.cluster.local", ".svc")
DRIVE_ID = re.compile(r"^[A-Za-z0-9_-]{10,200}$")


class _SourceLimits(BaseModel):
    model_config = ConfigDict(frozen=True)

    max_depth: int = Field(20, ge=0, le=100)
    max_entries: int = Field(10_000, ge=1)
    max_file_bytes: int = Field(50 * 1024 * 1024, ge=1)


class NextcloudSource(_SourceLimits):
    base_url: str  # https://cloud.example.org (or a sub path); http only for localhost
    username: str
    app_password: SecretStr
    root: str  # folder inside the account's files, e.g. "Audit"; "/" for all of them


class DriveSource(_SourceLimits):
    service_account_file: Path
    folder_id: str


class FolderSource(_SourceLimits):
    path: Path
    # Source id and label; several folder sources may be configured (FOLDER_SOURCE_PATH, comma-separated).
    name: str = "folder"


class SourceSettings(BaseSettings):
    """Source settings only, so `preflight` runs without the demo login settings."""

    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False, extra="ignore")

    nextcloud_url: str | None = None
    nextcloud_username: str | None = None
    nextcloud_app_password: SecretStr | None = None
    nextcloud_root: str | None = None
    # Plain http to a Service inside the same Kubernetes cluster (*.svc.cluster.local, *.svc): traffic stays
    # on the pod network behind NetworkPolicies. Off by default; everything else needs https.
    nextcloud_allow_cluster_http: bool = False

    drive_service_account_file: Path | None = None
    drive_folder_id: str | None = None

    # Off by default, so the bundled set is not counted next to the same files in Drive and Nextcloud.
    # One path, or several separated by commas: each becomes its own source, in the order given.
    folder_source_enabled: bool = False
    folder_source_path: str | Path | None = None

    @model_validator(mode="after")
    def _check_sources(self) -> SourceSettings:
        problems = source_problems(self)
        if problems:
            raise ConfigError("; ".join(problems))
        return self

    def nextcloud_source(self) -> NextcloudSource | None:
        if (
            self.nextcloud_url is None
            or self.nextcloud_username is None
            or self.nextcloud_app_password is None
            or self.nextcloud_root is None
        ):
            return None
        return NextcloudSource(
            base_url=self.nextcloud_url.rstrip("/"),
            username=self.nextcloud_username,
            app_password=self.nextcloud_app_password,
            root=self.nextcloud_root,
        )

    def drive_source(self) -> DriveSource | None:
        if self.drive_folder_id is None or self.drive_service_account_file is None:
            return None
        return DriveSource(service_account_file=self.drive_service_account_file, folder_id=self.drive_folder_id)

    def folder_paths(self) -> list[Path]:
        if self.folder_source_path is None:
            return []
        if isinstance(self.folder_source_path, Path):
            return [self.folder_source_path]
        return [Path(p.strip()) for p in self.folder_source_path.split(",") if p.strip()]

    def folder_sources(self) -> list[FolderSource]:
        if not self.folder_source_enabled:
            return []
        paths = self.folder_paths()
        if len(paths) == 1:
            return [FolderSource(path=paths[0])]
        return [FolderSource(path=p, name=f"folder-{p.name}") for p in paths]

    def folder_source(self) -> FolderSource | None:
        found = self.folder_sources()
        return found[0] if found else None


def source_problems(s: SourceSettings) -> list[str]:
    out: list[str] = []
    nc = {
        "NEXTCLOUD_URL": s.nextcloud_url,
        "NEXTCLOUD_USERNAME": s.nextcloud_username,
        "NEXTCLOUD_APP_PASSWORD": s.nextcloud_app_password,
        "NEXTCLOUD_ROOT": s.nextcloud_root,
    }
    if any(v is not None for v in nc.values()):
        missing = [k for k, v in nc.items() if v is None or (isinstance(v, str) and not v.strip())]
        if missing:
            out.append(f"Nextcloud source is half-configured: {', '.join(missing)} missing")
    if s.nextcloud_url is not None:
        out += _nextcloud_url_problems(s.nextcloud_url, s.nextcloud_allow_cluster_http)
    if (s.drive_folder_id is None) != (s.drive_service_account_file is None):
        missing_drive = "DRIVE_FOLDER_ID" if s.drive_folder_id is None else "DRIVE_SERVICE_ACCOUNT_FILE"
        out.append(f"Drive source is half-configured: {missing_drive} missing")
    if s.drive_folder_id is not None and not DRIVE_ID.match(s.drive_folder_id):
        out.append("DRIVE_FOLDER_ID is not a Drive folder id")
    if s.drive_service_account_file is not None and not s.drive_service_account_file.is_file():
        out.append("DRIVE_SERVICE_ACCOUNT_FILE does not name a readable file")
    if s.folder_source_enabled:
        paths = s.folder_paths()
        if not paths:
            out.append("FOLDER_SOURCE_ENABLED needs FOLDER_SOURCE_PATH")
        elif any(not p.is_dir() for p in paths):
            out.append("FOLDER_SOURCE_PATH is not a directory")
        elif len({p.name for p in paths}) != len(paths):
            out.append("FOLDER_SOURCE_PATH: two folders with the same name")
    return out


def _nextcloud_url_problems(url: str, allow_cluster_http: bool = False) -> list[str]:
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return ["NEXTCLOUD_URL is not a URL"]
    if not host:
        return ["NEXTCLOUD_URL has no host"]
    if parts.username is not None or parts.password is not None or parts.query or parts.fragment:
        return ["NEXTCLOUD_URL must not carry credentials, a query or a fragment"]
    if parts.scheme == "https" or (parts.scheme == "http" and host in LOCAL_HOSTS):
        return []
    if parts.scheme == "http" and host.endswith(CLUSTER_SUFFIXES):
        if allow_cluster_http:
            return []
        return ["NEXTCLOUD_URL uses http to a cluster Service: set NEXTCLOUD_ALLOW_CLUSTER_HTTP=true to allow it"]
    return ["NEXTCLOUD_URL must use https (http only for localhost, or a cluster Service when allowed)"]


class Settings(SourceSettings):
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False, extra="ignore")

    display_name: str = Field(DEFAULT_DISPLAY_NAME, min_length=1, max_length=40)
    base_url: str = DEFAULT_BASE_URL

    auth_mode: AuthMode = AuthMode.PASSWORD
    # OIDC (AUTH_MODE=oidc): the issuer as it appears in `iss`, the client id the token must be issued to
    # (`aud`), and where to fetch the issuer's signing keys (may be an in-cluster address).
    oidc_issuer: str | None = None
    oidc_client_id: str | None = None
    oidc_jwks_url: str | None = None
    # Where "sign out" goes (the login proxy's sign-out route).
    oidc_sign_out_url: str = "/oauth2/sign_out"
    # Comma-separated e-mail addresses allowed to sign in (the dev user list); empty allows every user the
    # issuer accepts. Checked against the verified token, not a header.
    allowed_users: str = ""
    # Comma-separated addresses that are owners of the demo workspace (linked at their first sign-in).
    demo_workspace_owners: str = ""
    # Signed-in users may create workspaces of their own (they become the owner).
    allow_workspace_creation: bool = True

    # Shared demo login (AUTH_MODE=password, local development): one password, a session cookie.
    demo_password: SecretStr | None = None
    session_secret: SecretStr | None = None
    session_max_age_seconds: int = 12 * 3600
    cookie_secure: bool = True

    # Audit log retention in days (event-log spec): at least 365; the database enforces the same floor.
    event_retention_days: int = 400

    data_mode: DataMode = DataMode.SAMPLE
    data_class: DataClass = DataClass.SYNTHETIC

    llm_provider: LlmProviderKind = LlmProviderKind.FAKE
    llm_region: str | None = None
    # Model id per role. No model id appears in code: a profile in LLM_MODELS_FILE gives one per role
    # (claude_cli and anthropic), and LLM_MODEL_<ROLE> in the environment overrides a role.
    llm_models_file: Path = REPO_ROOT / "models" / "profiles.yaml"
    llm_model_profile: str | None = None  # None: the file's default profile
    llm_model_claims: str | None = None
    llm_model_summarize: str | None = None
    llm_model_compare: str | None = None
    llm_model_triage: str | None = None
    llm_model_prepare: str | None = None
    llm_model_select: str | None = None
    # The Anthropic API key (LLM_PROVIDER=anthropic, synthetic data only); never logged or stored.
    anthropic_api_key: SecretStr | None = None
    # Bedrock entry marked as having no provider-side retention (required for customer data).
    llm_model_no_retention: bool = False

    database_url: SecretStr | None = None
    # Only for `migrate`: a role that owns the schema. The role in DATABASE_URL then gets row access only,
    # so the running application cannot switch off row-level security (docs/reference/configuration.md).
    migration_database_url: SecretStr | None = None

    # Scan limits (design: token budget). The estimate before any call, and the running total, stay under
    # the budget. The budget comes from the workspace's plan (src/theauditflow/plans.py); TOKEN_BUDGET is the
    # budget of the `trial` plan (the demo workspace and new workspaces), and PLAN_TOKEN_BUDGETS overrides the
    # built-in budget of other plans: `scan_included=40000000,saas_included=70000000`.
    token_budget: int = Field(3_000_000, ge=1)
    plan_token_budgets: str = ""
    # Model calls in flight at once. Claude Code starts one process per call; keep this small.
    llm_concurrency: int = Field(2, ge=1, le=8)
    # Candidate passages sent per triage call (design: candidate passages); the cut is recorded.
    triage_max_passages: int = Field(200, ge=5)
    # With more candidates than this, the select role (a cheaper model) first picks at most this many
    # passages per requirement, and only those go to triage. 0 switches selection off.
    triage_select_passages: int = Field(24, ge=0, le=24)
    # How step 1 cuts when there are more passages than TRIAGE_MAX_PASSAGES: `count` (a raw count of query
    # words, the default) or `bm25` (weighted, length-corrected, with a code-built context line). The
    # default changes only on measured end recall (docs/reference/eval-2026-12-26-passage-recall.md).
    triage_prefilter: str = Field("count", pattern=r"^(count|bm25)$")
    # What billed model calls may cost per calendar month (UTC), over every workspace of this instance
    # (src/theauditflow/spend.py). At or above the cap a cloud scan or model step is refused and a running
    # scan stops as partial; ingest-only scans always run. The credit is what the report line compares
    # with. Prices per model id: `prices.yaml` next to LLM_MODELS_FILE.
    llm_monthly_budget_usd: float = Field(180.0, ge=0)
    llm_monthly_credit_usd: float = Field(200.0, ge=0)
    # Part of the cache key for model answers: the evaluation sets it per run, so runs are independent.
    llm_cache_salt: str = ""
    # Near duplicates: Jaccard over five-word shingles at or above this joins a version group.
    near_duplicate_threshold: float = Field(0.80, gt=0, le=1)

    # Masking before the model (ADR 0014). Whether a workspace masks is its owner's choice (off by
    # default); these settings make it possible. MASKING_SECRET derives each workspace's placeholder key
    # (at least 32 characters, never logged); MASKING_NER_URL is our own OpenAnonymiser Light instance.
    # With masking on and either missing, a scan stops before any model call (`masking_unavailable`).
    masking_secret: SecretStr | None = None
    masking_ner_url: str | None = None
    masking_ner_timeout_s: float = Field(120.0, gt=0, le=600)
    masking_ner_language: str = Field("nl", pattern=r"^(nl|en)$")

    normpack_dir: Path = REPO_ROOT / "normpacks"
    sample_dir: Path = REPO_ROOT / "eval" / "demo"
    web_dir: Path = REPO_ROOT / "web" / "dist"
    # The product site (static, Dutch and English). Served at /site/ behind the same login as the app.
    site_dir: Path = REPO_ROOT / "site"
    # The site's contact address: every mailto link and the visible address. One value, so moving to
    # another mailbox is one line here or one environment variable in the deployment.
    site_contact_email: str = Field("mark@westerweel.work", pattern=r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
    # Where the source code lives, shown as text on the open-source page (the site links nowhere else).
    site_source_repo: str = Field("github.com/MWest2020/theauditflow", min_length=3, max_length=120)

    @model_validator(mode="after")
    def _check(self) -> Settings:
        problems = list(startup_problems(self))
        if problems:
            raise ConfigError("; ".join(problems))
        return self

    def plan_budgets(self) -> dict[Plan, int]:
        from theauditflow.plans import parse_plan_budgets

        return parse_plan_budgets(self.plan_token_budgets)

    def allowed_user_set(self) -> frozenset[str]:
        return frozenset(u.strip().lower() for u in self.allowed_users.split(",") if u.strip())

    def demo_owner_list(self) -> list[str]:
        return [u.strip().lower() for u in self.demo_workspace_owners.split(",") if u.strip()]

    @property
    def prices_file(self) -> Path:
        return self.llm_models_file.parent / "prices.yaml"

    @property
    def provider_location(self) -> str:
        """Where model calls go: `local` (fake: nothing leaves the instance) or `cloud`."""
        return "local" if self.llm_provider is LlmProviderKind.FAKE else "cloud"

    def model_for(self, role: str) -> str | None:
        value = getattr(self, f"llm_model_{role}", None)
        if isinstance(value, str) and value:
            return value
        if self.llm_provider in (LlmProviderKind.CLAUDE_CLI, LlmProviderKind.ANTHROPIC):
            return model_profile(self.llm_models_file, self.llm_model_profile).get(role)
        return None


@lru_cache(maxsize=8)
def model_profile(path: Path, name: str | None) -> dict[str, str]:
    """One profile of the model file: role -> model id. An unknown profile is a configuration error."""
    import yaml

    if not path.is_file():
        return {}
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    profiles = raw.get("profiles") or {}
    chosen = name or raw.get("default")
    if chosen not in profiles:
        raise ConfigError(f"LLM_MODEL_PROFILE: no profile {chosen!r} in {path} (profiles: {', '.join(profiles)})")
    return {str(k): str(v) for k, v in profiles[chosen].items()}


def startup_problems(s: Settings) -> list[str]:
    out: list[str] = []
    if s.llm_provider in (LlmProviderKind.CLAUDE_CLI, LlmProviderKind.ANTHROPIC):
        try:
            model_profile(s.llm_models_file, s.llm_model_profile)
        except ConfigError as exc:
            out.append(str(exc))
    if s.auth_mode is AuthMode.PASSWORD:
        if s.demo_password is None or len(s.demo_password.get_secret_value()) < 12:
            out.append("DEMO_PASSWORD must be set (at least 12 characters)")
        if s.session_secret is None or len(s.session_secret.get_secret_value()) < 32:
            out.append("SESSION_SECRET must be set (at least 32 characters)")
    if s.auth_mode is AuthMode.OIDC:
        missing = [
            k
            for k, v in (
                ("OIDC_ISSUER", s.oidc_issuer),
                ("OIDC_CLIENT_ID", s.oidc_client_id),
                ("OIDC_JWKS_URL", s.oidc_jwks_url),
            )
            if not v
        ]
        if missing:
            out.append(f"AUTH_MODE=oidc requires {', '.join(missing)}")
        if s.data_class is DataClass.SYNTHETIC and not s.allowed_users.strip():
            out.append("AUTH_MODE=oidc on a dev instance requires ALLOWED_USERS (the dev user list)")
    if s.auth_mode is AuthMode.PASSWORD and s.data_class is DataClass.CUSTOMER:
        out.append("AUTH_MODE=password is for local development; DATA_CLASS=customer requires AUTH_MODE=oidc")
    from theauditflow.plans import parse_plan_budgets

    try:
        parse_plan_budgets(s.plan_token_budgets)
    except ValueError as exc:
        out.append(str(exc))
    if s.event_retention_days < 365:
        out.append("EVENT_RETENTION_DAYS must be at least 365")
    if not s.base_url.startswith(("http://", "https://")):
        out.append("BASE_URL must start with http:// or https://")
    # Provider allowed by data class (llm-provider spec).
    if s.llm_provider in (LlmProviderKind.CLAUDE_CLI, LlmProviderKind.ANTHROPIC) and (
        s.data_class is not DataClass.SYNTHETIC
    ):
        out.append(f"LLM_PROVIDER={s.llm_provider} requires DATA_CLASS=synthetic")
    # The API key is checked where it is used: the provider refuses to start without it, and the worker
    # builds the provider at start. The API and the migrate step need no key (dev cluster: worker only).
    if s.data_class is DataClass.CUSTOMER:
        if s.llm_provider is not LlmProviderKind.BEDROCK:
            out.append("DATA_CLASS=customer requires LLM_PROVIDER=bedrock")
        elif s.llm_region not in EU_REGIONS:
            out.append("DATA_CLASS=customer requires LLM_REGION inside the EU")
        elif not s.llm_model_no_retention:
            out.append("DATA_CLASS=customer requires a model entry without provider-side retention")
    if s.masking_secret is not None and len(s.masking_secret.get_secret_value()) < 32:
        out.append("MASKING_SECRET must be at least 32 characters")
    if s.masking_ner_url is not None:
        out += [p.replace("NEXTCLOUD_URL", "MASKING_NER_URL") for p in _nextcloud_url_problems(s.masking_ner_url, True)]
    # Masking is the owner's choice per workspace; customer data needs an instance that can do it.
    if s.data_class is DataClass.CUSTOMER and (s.masking_secret is None or not s.masking_ner_url):
        out.append("DATA_CLASS=customer requires MASKING_SECRET and MASKING_NER_URL, so a workspace can mask")
    if s.data_class is DataClass.CUSTOMER and s.data_mode is DataMode.SAMPLE:
        out.append("DATA_MODE=sample shows synthetic data only; it cannot run with DATA_CLASS=customer")
    if s.data_mode is DataMode.SCAN and s.database_url is None:
        out.append("DATA_MODE=scan requires DATABASE_URL")
    return out


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
