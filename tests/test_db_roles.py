"""The application's database role cannot switch row-level security off (design: migration role).

The schema belongs to the migration role; the application role has row access only. These tests run
as the application role against the session database, and once against a fresh database that starts
the old way (the application role owns everything) to show that `migrate` takes ownership over.
"""

from __future__ import annotations

import uuid

import psycopg
import pytest

from tests.conftest import APP_ROLE, MIGRATE_ROLE, _with
from theauditflow.db import Database, app_role_of, migrate


@pytest.mark.parametrize(
    "statement",
    [
        "alter table event disable row level security",
        "alter table decision no force row level security",
        "drop policy workspace_isolation on decision",
        "alter table event disable trigger event_append_only",
        "create table sneaky (id int)",
        "truncate event",
        "alter table workspace_style owner to taf_app",
    ],
)
def test_app_role_cannot_change_the_schema(db_url: str, statement: str) -> None:
    with psycopg.connect(db_url) as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute(statement)


def test_app_role_owns_nothing_and_reads_and_writes(db_url: str) -> None:
    with psycopg.connect(db_url) as conn:
        owned = conn.execute(
            "select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = 'public' and c.relowner = (select oid from pg_roles where rolname = current_user)"
        ).fetchone()
        assert owned == (0,)
        assert conn.execute("select count(*) from decision").fetchone() == (0,)  # RLS: no workspace, no rows


def test_app_role_from_url() -> None:
    assert app_role_of("postgresql://lantri:secret@host:5432/lantri") == "lantri"
    assert app_role_of("postgresql://host/db") is None


def test_migrate_takes_over_from_a_deployment_where_the_app_owned_the_schema(admin_url: str) -> None:
    name = f"t_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f"create database {name} owner {APP_ROLE}")  # type: ignore[arg-type]
        conn.execute(f"grant {APP_ROLE} to {MIGRATE_ROLE}")  # type: ignore[arg-type]
    try:
        app = _with(admin_url, user=APP_ROLE, password=APP_ROLE, path=f"/{name}")
        mig = _with(admin_url, user=MIGRATE_ROLE, password=MIGRATE_ROLE, path=f"/{name}")
        with psycopg.connect(_with(admin_url, path=f"/{name}"), autocommit=True) as conn:
            conn.execute(f"alter schema public owner to {APP_ROLE}")  # type: ignore[arg-type]
        migrate(Database(app))  # the old way: the app role owns the tables
        migrate(Database(mig), APP_ROLE)
        with psycopg.connect(app) as conn:
            owners = conn.execute(
                "select distinct pg_get_userbyid(c.relowner) from pg_class c "
                "join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'public' and c.relkind = 'r'"
            ).fetchall()
            assert owners == [(MIGRATE_ROLE,)]
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute("alter table event disable row level security")
    finally:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(f"revoke {APP_ROLE} from {MIGRATE_ROLE}")  # type: ignore[arg-type]
            conn.execute(f"drop database {name} with (force)")  # type: ignore[arg-type]
