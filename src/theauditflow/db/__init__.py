"""Database helper (design: data model). All tenant queries go through `Database.tx(workspace_id)`.

`tx` opens one transaction and sets `app.workspace_id` for it, the seam that row-level security in
`add-platform-foundation` uses; until then every query names `workspace_id = %(ws)s` itself, and the
helper always passes `ws`. Tables without `workspace_id` are listed in `GLOBAL_TABLES`; a test fails
on any other table that lacks it.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from importlib import resources
from typing import Any
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

GLOBAL_TABLES = frozenset({"workspace", "schema_migration"})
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
    def tx(self, workspace_id: UUID) -> Iterator[Tx]:
        with self.connect() as conn, conn.transaction():
            conn.execute("select set_config('app.workspace_id', %s, true)", [str(workspace_id)])
            yield Tx(conn, workspace_id)

    @contextmanager
    def global_tx(self) -> Iterator[psycopg.Connection[Row]]:
        """For the job queue, migrations and the workspace list only."""
        with self.connect() as conn, conn.transaction():
            yield conn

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


def migrate(db: Database) -> list[str]:
    """Apply pending migrations, each in its own transaction. Returns the names applied."""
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
            for version, name, sql in migration_files():
                if version in done:
                    continue
                with conn.transaction():
                    conn.execute(sql.encode())
                    conn.execute("insert into schema_migration (version, name) values (%s, %s)", [version, name])
                applied.append(name)
        finally:
            conn.execute("select pg_advisory_unlock(%s)", [MIGRATION_LOCK])
            conn.commit()
    return applied


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)
