from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import Settings

PASSWORD = "correct horse battery"
TOKEN = "t" * 40


@pytest.fixture
def make_settings() -> Callable[..., Settings]:
    def make(**kw: Any) -> Settings:
        base: dict[str, Any] = {"demo_password": PASSWORD, "session_secret": "s" * 40, "api_token": TOKEN}
        base.update(kw)
        return Settings(**base)

    return make


@pytest.fixture
def settings(make_settings: Callable[..., Settings]) -> Settings:
    return make_settings()


@pytest.fixture
def client(settings: Settings) -> TestClient:
    auth.throttle.reset()
    return TestClient(create_app(settings), base_url="https://testserver")


@pytest.fixture
def signed_in(client: TestClient) -> TestClient:
    r = client.post("/v1/session", json={"password": PASSWORD})
    assert r.status_code == 200
    return client


# --- PostgreSQL ------------------------------------------------------------------------------------
# verify.sh starts a throwaway server and sets TEST_DATABASE_URL (and REQUIRE_DB=1, so a missing database
# fails the run instead of skipping). One database per test session; tables are emptied between tests.

import os  # noqa: E402
import uuid  # noqa: E402
from collections.abc import Iterator  # noqa: E402

import psycopg  # noqa: E402

from theauditflow.db import Database, migrate  # noqa: E402


@pytest.fixture(scope="session")
def db_url() -> Iterator[str]:
    base = os.environ.get("TEST_DATABASE_URL")
    if not base:
        if os.environ.get("REQUIRE_DB") == "1":
            pytest.fail("TEST_DATABASE_URL is not set")
        pytest.skip("TEST_DATABASE_URL is not set")
    name = f"t_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(base, autocommit=True) as conn:
        conn.execute(f"create database {name}")  # type: ignore[arg-type]
    url = base.rsplit("/", 1)[0] + "/" + name
    migrate(Database(url))
    yield url
    with psycopg.connect(base, autocommit=True) as conn:
        conn.execute(f"drop database {name} with (force)")  # type: ignore[arg-type]


@pytest.fixture
def db(db_url: str) -> Database:
    database = Database(db_url)
    with database.connect() as conn:
        tables = [
            r["tablename"]
            for r in conn.execute(
                "select tablename from pg_tables where schemaname = 'public' and tablename <> 'schema_migration'"
            ).fetchall()
        ]
        conn.execute(f"truncate {', '.join(tables)} cascade")  # type: ignore[arg-type]
        conn.commit()
    return database
