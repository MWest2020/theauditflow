from __future__ import annotations

import json
import os
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import jwt
import psycopg
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import Settings
from theauditflow.db import Database, migrate
from theauditflow.store import DEMO_WORKSPACE

PASSWORD = "correct horse battery"
ISSUER = "https://issuer.test/realms/test"
CLIENT_ID = "audit-test"
# The application's database role in tests: row access only, not a superuser, cannot bypass row-level
# security, like the role in the cluster. A superuser would see every row. The schema belongs to the
# migration role, as in the cluster, so the application role cannot switch row-level security off.
APP_ROLE = "taf_app"
MIGRATE_ROLE = "taf_migrate"
UNSCOPED = ("/v1/session", "/v1/me", "/v1/workspaces")  # exact paths; and everything under /v1/workspaces/


class WsClient(TestClient):
    """Sends `/v1/<path>` to `/v1/workspaces/<ws>/<path>`, so most tests name only the resource."""

    ws: str = str(DEMO_WORKSPACE)

    def request(self, method: str, url: Any, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
        u = str(url)
        path = u.split("?", 1)[0]
        if u.startswith("/v1/") and path not in UNSCOPED and not u.startswith("/v1/workspaces/"):
            u = f"/v1/workspaces/{self.ws}/{u[4:]}"
        return super().request(method, u, *args, **kwargs)


# --- PostgreSQL ------------------------------------------------------------------------------------
# verify.sh starts a throwaway server and sets TEST_DATABASE_URL (and REQUIRE_DB=1, so a missing database
# fails the run instead of skipping). One database per test session; tables are emptied between tests.


def _with(url: str, user: str | None = None, password: str | None = None, path: str | None = None) -> str:
    p = urlsplit(url)
    if user is None:
        userinfo = p.netloc.rsplit("@", 1)[0] + "@" if "@" in p.netloc else ""
    else:
        userinfo = f"{user}:{password}@" if password else f"{user}@"
    hostport = f"{p.hostname}:{p.port}" if p.port else str(p.hostname or "")
    return urlunsplit((p.scheme, userinfo + hostport, path if path is not None else p.path, p.query, ""))


@pytest.fixture(scope="session")
def admin_url() -> Iterator[str]:
    """A superuser connection to the test database: for setup and for looking past row-level security."""
    base = os.environ.get("TEST_DATABASE_URL")
    if not base:
        if os.environ.get("REQUIRE_DB") == "1":
            pytest.fail("TEST_DATABASE_URL is not set")
        pytest.skip("TEST_DATABASE_URL is not set")
    name = f"t_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(base, autocommit=True) as conn:
        for role in (APP_ROLE, MIGRATE_ROLE):
            exists = conn.execute("select 1 from pg_roles where rolname = %s", [role]).fetchone()
            if not exists:
                conn.execute(
                    f"create role {role} login nosuperuser nobypassrls nocreaterole password '{role}'"  # type: ignore[arg-type]
                )
        conn.execute(f"create database {name} owner {MIGRATE_ROLE}")  # type: ignore[arg-type]
    url = _with(base, path=f"/{name}")
    yield url
    with psycopg.connect(base, autocommit=True) as conn:
        conn.execute(f"drop database {name} with (force)")  # type: ignore[arg-type]


@pytest.fixture(scope="session")
def migrate_url(admin_url: str) -> str:
    return _with(admin_url, user=MIGRATE_ROLE, password=MIGRATE_ROLE)


@pytest.fixture(scope="session")
def db_url(admin_url: str, migrate_url: str) -> str:
    url = _with(admin_url, user=APP_ROLE, password=APP_ROLE)
    with psycopg.connect(url) as conn:
        row = conn.execute("select rolsuper, rolbypassrls from pg_roles where rolname = current_user").fetchone()
        assert row == (False, False), "tests must run as a role that row-level security applies to"
    migrate(Database(migrate_url), APP_ROLE)
    return url


@pytest.fixture
def db(db_url: str, migrate_url: str) -> Database:
    database = Database(db_url)
    with Database(migrate_url).connect() as conn:  # the schema's owner may truncate; the app role may not
        tables = [
            r["tablename"]
            for r in conn.execute(
                "select tablename from pg_tables where schemaname = 'public' and tablename <> 'schema_migration'"
            ).fetchall()
        ]
        conn.execute(f"truncate {', '.join(tables)} cascade")  # type: ignore[arg-type]
        conn.commit()
    return database


@pytest.fixture
def admin(admin_url: str, db: Database) -> Database:
    return Database(admin_url)


# --- settings and clients -------------------------------------------------------------------------


@pytest.fixture
def make_settings(db: Database) -> Callable[..., Settings]:
    def make(**kw: Any) -> Settings:
        base: dict[str, Any] = {"demo_password": PASSWORD, "session_secret": "s" * 40, "database_url": db.url}
        base.update(kw)
        return Settings(**base)

    return make


@pytest.fixture
def settings(make_settings: Callable[..., Settings]) -> Settings:
    return make_settings()


@pytest.fixture
def client(settings: Settings) -> WsClient:
    auth.throttle.reset()
    return WsClient(create_app(settings), base_url="https://testserver")


@pytest.fixture
def signed_in(client: WsClient) -> WsClient:
    r = client.post("/v1/session", json={"password": PASSWORD})
    assert r.status_code == 200
    return client


# --- OIDC: a test issuer with its own key ---------------------------------------------------------


class Issuer:
    """Signs ID tokens; serves its JWKS over http on localhost (the client refuses other schemes)."""

    def __init__(self, folder: Path) -> None:
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key()))
        jwk.update({"kid": "k1", "use": "sig", "alg": "RS256"})
        body = json.dumps({"keys": [jwk]}).encode()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args: Any) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.jwks_url = f"http://127.0.0.1:{self.server.server_address[1]}/certs"

    def token(self, email: str, sub: str | None = None, **claims: Any) -> str:
        now = int(time.time())
        body = {
            "iss": ISSUER,
            "aud": CLIENT_ID,
            "sub": sub or f"sub-{email}",
            "email": email,
            "email_verified": True,
            "name": email.split("@")[0].title(),
            "iat": now,
            "exp": now + 300,
            "sid": f"sid-{email}",
        }
        body.update(claims)
        return jwt.encode(body, self.key, algorithm="RS256", headers={"kid": "k1"})


@pytest.fixture(scope="session")
def issuer(tmp_path_factory: pytest.TempPathFactory) -> Issuer:
    return Issuer(tmp_path_factory.mktemp("issuer"))


ALLOWED = "owner@example.org,consultant@example.org,auditor@example.org,viewer@example.org,outsider@example.org"


@pytest.fixture
def oidc_settings(make_settings: Callable[..., Settings], issuer: Issuer) -> Settings:
    return make_settings(
        auth_mode="oidc",
        oidc_issuer=ISSUER,
        oidc_client_id=CLIENT_ID,
        oidc_jwks_url=issuer.jwks_url,
        allowed_users=ALLOWED,
        demo_workspace_owners="owner@example.org",
        demo_password=None,
        session_secret=None,
    )


@pytest.fixture
def oidc_app(oidc_settings: Settings) -> Any:
    return create_app(oidc_settings)


@pytest.fixture
def as_user(oidc_app: Any, issuer: Issuer) -> Callable[[str], WsClient]:
    """A client signed in as the given address (the ID token in the Authorization header)."""

    def make(email: str, **claims: Any) -> WsClient:
        c = WsClient(oidc_app, base_url="https://testserver")
        c.headers["Authorization"] = f"Bearer {issuer.token(email, **claims)}"
        return c

    return make


@pytest.fixture
def roles(as_user: Callable[[str], WsClient]) -> dict[str, WsClient]:
    """One signed-in client per role in the demo workspace; the owner adds the others."""
    owner = as_user("owner@example.org")
    assert owner.get("/v1/me").status_code == 200
    for role in ("consultant", "auditor", "viewer"):
        r = owner.post("/v1/members", json={"email": f"{role}@example.org", "role": role})
        assert r.status_code == 201, r.text
    return {r: as_user(f"{r}@example.org") for r in ("owner", "consultant", "auditor", "viewer")}
