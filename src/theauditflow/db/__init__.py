"""Database helper (design: data model, row-level security). All tenant queries go through `Database.tx`.

`tx(workspace_id)` opens one transaction and sets `app.workspace_id` for it; forced row-level security
on every tenant table (migration 0002) then shows and accepts only that workspace's rows. Queries
still name `workspace_id = %(ws)s` themselves, and the helper always passes `ws`: two locks, not one.
Without the setting (`global_tx`) every tenant table is empty. Tables without `workspace_id`, and the
job queue, are listed in `GLOBAL_TABLES`; a test fails on any other table without the policy.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from importlib import resources
from typing import Any
from uuid import UUID

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

# Global: no tenant content. `job` holds ids and counters only and is claimed across workspaces;
# `model_spend` holds the month's billed amounts per provider (src/theauditflow/spend.py).
GLOBAL_TABLES = frozenset({"workspace", "schema_migration", "account", "app_user", "job", "model_spend"})
MIGRATION_LOCK = 7_204_118_301  # pg_advisory_lock key: one migrator at a time

Row = dict[str, Any]
Params = Mapping[str, Any]


def jsonb(value: Any) -> Jsonb:
    return Jsonb(value)


class Tx:
    """One transaction for one workspace. Every call passes `ws` as a parameter."""

    def __init__(self, conn: psycopg.Connection[Row], workspace_id: UUID) -> None:
        self.conn, self.workspace_id = conn, workspace_id

    def _params(self, params: Params | None) -> dict[str, Any]:
        return {"ws": self.workspace_id, **(params or {})}

    def execute(self, sql: str, params: Params | None = None) -> int:
        cur = self.conn.execute(sql.encode(), self._params(params))
        return cur.rowcount

    def all(self, sql: str, params: Params | None = None) -> list[Row]:
        return self.conn.execute(sql.encode(), self._params(params)).fetchall()

    def one(self, sql: str, params: Params | None = None) -> Row | None:
        return self.conn.execute(sql.encode(), self._params(params)).fetchone()

    def many(self, sql: str, rows: Sequence[Params]) -> None:
        if not rows:
            return
        with self.conn.cursor() as cur:
            cur.executemany(sql.encode(), [self._params(r) for r in rows])


class Database:
    def __init__(self, url: str) -> None:
        self.url = url

    def connect(self) -> psycopg.Connection[Row]:
        return psycopg.connect(self.url, row_factory=dict_row, connect_timeout=5)

    @contextmanager
    def tx(self, workspace_id: UUID, user_id: UUID | None = None) -> Iterator[Tx]:
        with self.connect() as conn, conn.transaction():
            conn.execute("select set_config('app.workspace_id', %s, true)", [str(workspace_id)])
            if user_id is not None:
                conn.execute("select set_config('app.user_id', %s, true)", [str(user_id)])
            yield Tx(conn, workspace_id)

    @contextmanager
    def user_tx(self, user_id: UUID) -> Iterator[psycopg.Connection[Row]]:
        """No workspace: global tables plus the user's own memberships (to list their workspaces)."""
        with self.connect() as conn, conn.transaction():
            conn.execute("select set_config('app.user_id', %s, true)", [str(user_id)])
            yield conn

    @contextmanager
    def global_tx(self) -> Iterator[psycopg.Connection[Row]]:
        """Global tables only (job queue, workspaces, users); every tenant table reads empty here."""
        with self.connect() as conn, conn.transaction():
            yield conn

    def workspace_ids(self) -> list[UUID]:
        with self.global_tx() as conn:
            return [r["id"] for r in conn.execute("select id from workspace order by created_at").fetchall()]

    def ping(self) -> bool:
        try:
            with self.connect() as conn:
                conn.execute("select 1")
            return True
        except psycopg.Error:
            return False


# --- migrations -----------------------------------------------------------------------------------


def migration_files() -> list[tuple[int, str, str]]:
    folder = resources.files("theauditflow.db") / "migrations"
    out = []
    for entry in folder.iterdir():
        name = entry.name
        if name.endswith(".sql"):
            out.append((int(name.split("_", 1)[0]), name, entry.read_text(encoding="utf-8")))
    return sorted(out)


def migrate(db: Database, app_role: str | None = None) -> list[str]:
    """Apply pending migrations, each in its own transaction. Returns the names applied.

    `app_role`: run as a separate migration role that owns the schema, and leave the application role
    with row access only (select, insert, update, delete). A role that does not own a table cannot
    disable or un-force its row-level security, drop its policy or change its triggers. Objects the
    application role still owns (a deployment from before the split) move to the migration
    role first; that needs the migration role to be a member of the application role."""
    applied: list[str] = []
    with db.connect() as conn:
        conn.execute("select pg_advisory_lock(%s)", [MIGRATION_LOCK])
        try:
            conn.execute(
                "create table if not exists schema_migration "
                "(version int primary key, name text not null, applied_at timestamptz not null default now())"
            )
            conn.commit()
            done = {r["version"] for r in conn.execute("select version from schema_migration").fetchall()}
            for version, name, script in migration_files():
                if version in done:
                    continue
                with conn.transaction():
                    conn.execute(script.encode())
                    conn.execute("insert into schema_migration (version, name) values (%s, %s)", [version, name])
                applied.append(name)
            if app_role is not None:
                with conn.transaction():
                    _hand_over(conn, app_role)
        finally:
            conn.execute("select pg_advisory_unlock(%s)", [MIGRATION_LOCK])
            conn.commit()
    return applied


def _hand_over(conn: psycopg.Connection[Row], app_role: str) -> None:
    me = conn.execute("select current_user as u").fetchone()
    if me is None or me["u"] == app_role:
        raise ValueError("the migration role must differ from the application role")
    role = sql.Identifier(app_role)
    # Objects in the public schema the application role still owns move to the migration role, one by
    # one (not REASSIGN OWNED, which would also try to move the database itself). Sequences owned by a
    # column, policies and triggers follow their table.
    if conn.execute("select 1 from pg_roles where rolname = %s", [app_role]).fetchone() is None:
        raise ValueError(f"no database role {app_role!r}")
    tables = conn.execute(
        "select c.relname, c.relkind from pg_class c join pg_namespace n on n.oid = c.relnamespace "
        "where n.nspname = 'public' and c.relkind in ('r', 'p', 'v', 'm', 'S') "
        "and pg_get_userbyid(c.relowner) = %s "
        "and not exists (select 1 from pg_depend d where d.objid = c.oid and d.deptype in ('a', 'i'))",
        [app_role],
    ).fetchall()
    kinds = {"r": "table", "p": "table", "v": "view", "m": "materialized view", "S": "sequence"}
    for t in tables:
        conn.execute(
            sql.SQL("alter {} {} owner to current_user").format(
                sql.SQL(kinds[t["relkind"]]), sql.Identifier("public", t["relname"])
            )
        )
    funcs = conn.execute(
        "select p.oid::regprocedure::text as sig from pg_proc p join pg_namespace n on n.oid = p.pronamespace "
        "where n.nspname = 'public' and pg_get_userbyid(p.proowner) = %s",
        [app_role],
    ).fetchall()
    for f in funcs:
        conn.execute(sql.SQL("alter function {} owner to current_user").format(sql.SQL(f["sig"])))
    for stmt in (
        "grant usage on schema public to {}",
        "grant select, insert, update, delete on all tables in schema public to {}",
        "grant usage, select, update on all sequences in schema public to {}",
        "alter default privileges in schema public grant select, insert, update, delete on tables to {}",
        "alter default privileges in schema public grant usage, select, update on sequences to {}",
    ):
        conn.execute(sql.SQL(stmt).format(role))


def database_owned_by(db: Database, role: str) -> bool:
    """Whether the current database belongs to `role` (then that role can still create objects)."""
    with db.connect() as conn:
        row = conn.execute(
            "select pg_get_userbyid(datdba) = %s as own from pg_database where datname = current_database()", [role]
        ).fetchone()
    return bool(row and row["own"])


def app_role_of(url: str) -> str | None:
    """The user name in a PostgreSQL URL (the application's role when migrations run as another)."""
    from urllib.parse import unquote, urlsplit

    user = urlsplit(url).username
    return unquote(user) if user else None


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)
