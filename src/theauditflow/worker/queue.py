"""Job queue in PostgreSQL (design: job queue): claim with FOR UPDATE SKIP LOCKED, a 60 s lease renewed
every 15 s, three attempts with exponential delay. Job rows hold ids and counters only.

On start the worker closes scans that are open without a live job (`failed: interrupted`); a job whose
lease ran out is claimed again and resumes from stored results.
"""

from __future__ import annotations

import threading
import time
import uuid
from contextlib import contextmanager
from typing import Any

from theauditflow.db import Database, Row

LEASE_S = 60
RENEW_S = 15
BACKOFF_S = 10
ABANDONED_S = 900


def claim(db: Database, worker: str, batch: bool = False) -> Row | None:
    """The next job. A `batch` job (an evaluation run that asks the model in batches) goes only to a worker
    that asks for one; when none has come for `ABANDONED_S`, the evaluation is gone and any worker finishes
    the job with direct calls, so its scan does not stay open."""
    with db.global_tx() as conn:
        job = conn.execute(
            "select * from job where ((state = 'queued' and run_after <= now()) "
            "or (state = 'running' and lease_until < now())) and (batch = %(b)s or (batch and "
            "coalesce(lease_until, run_after) < now() - make_interval(secs => %(gone)s))) "
            "order by created_at for update skip locked limit 1",
            {"b": batch, "gone": ABANDONED_S},
        ).fetchone()
        if job is None:
            return None
        conn.execute(
            "update job set state = 'running', attempts = attempts + 1, "
            "lease_until = now() + make_interval(secs => %s), updated_at = now(), error = null where id = %s",
            [LEASE_S, job["id"]],
        )
        job["attempts"] += 1
        return job


@contextmanager
def lease(db: Database, job_id: uuid.UUID) -> Any:
    stop = threading.Event()

    def renew() -> None:
        while not stop.wait(RENEW_S):
            try:
                with db.global_tx() as conn:
                    conn.execute(
                        "update job set lease_until = now() + make_interval(secs => %s) "
                        "where id = %s and state = 'running'",
                        [LEASE_S, job_id],
                    )
            except Exception:  # noqa: S110 - the next renewal tries again; an expired lease is safe
                pass

    t = threading.Thread(target=renew, name=f"lease-{job_id}", daemon=True)
    t.start()
    try:
        yield
    finally:
        stop.set()
        t.join(1)


def done(db: Database, job: Row) -> None:
    with db.global_tx() as conn:
        conn.execute("update job set state = 'done', lease_until = null, updated_at = now() where id = %s", [job["id"]])
        if job["kind"] == "source":
            _maybe_analyse(conn, job)


def failed(db: Database, job: Row, error: str) -> bool:
    """Record a failed attempt. Returns True when the job will not be tried again."""
    final = bool(job["attempts"] >= job["max_attempts"])
    with db.global_tx() as conn:
        conn.execute(
            "update job set state = %s, error = %s, lease_until = null, updated_at = now(), "
            "run_after = now() + make_interval(secs => %s) where id = %s",
            ["failed" if final else "queued", error[:500], BACKOFF_S * 2 ** job["attempts"], job["id"]],
        )
        if final and job["kind"] == "source":
            _maybe_analyse(conn, job)
    return final


def _maybe_analyse(conn: Any, job: Row) -> None:
    """When every source job of a scan has ended, enqueue its analysis once (unique per scan)."""
    left = conn.execute(
        "select count(*) as n from job where scan_id = %s and kind = 'source' and state in ('queued', 'running')",
        [job["scan_id"]],
    ).fetchone()
    if left["n"] == 0:
        conn.execute(
            "insert into job (id, workspace_id, scan_id, kind, state, batch) "
            "values (%s, %s, %s, 'analyse', 'queued', %s) "
            "on conflict (scan_id, kind, source_id) do nothing",
            [uuid.uuid4(), job["workspace_id"], job["scan_id"], job["batch"]],
        )


def close_interrupted(db: Database) -> list[uuid.UUID]:
    """Scans open without any job that can still run them end as failed: interrupted (every workspace)."""
    closed: list[uuid.UUID] = []
    for ws in db.workspace_ids():
        with db.tx(ws) as tx:
            rows = tx.all(
                "update scan s set state = 'failed', reason = 'interrupted', finished_at = now(), step = 'done' "
                "where s.workspace_id = %(ws)s and s.state in ('queued', 'running') and not exists "
                "(select 1 from job j where j.scan_id = s.id and j.state in ('queued', 'running')) returning s.id"
            )
        closed += [r["id"] for r in rows]
    return closed


def purge_events(db: Database, retention_days: int) -> int:
    """The retention job (event-log spec): remove events older than the retention period, in every
    workspace. The database refuses to delete anything younger than 365 days whatever is asked here."""
    days = max(retention_days, 365)
    removed = 0
    for ws in db.workspace_ids():
        with db.tx(ws) as tx:
            tx.execute("select set_config('app.event_retention', 'on', true)")
            removed += tx.execute(
                "delete from event where workspace_id = %(ws)s and at < now() - make_interval(days => %(d)s)",
                {"d": days},
            )
    return removed


def wait_idle(db: Database, ws: uuid.UUID, scan_id: uuid.UUID, timeout_s: float = 600) -> str:
    """Poll until a scan has ended (for the CLI and tests)."""
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        with db.tx(ws) as tx:
            row = tx.one("select state from scan where workspace_id = %(ws)s and id = %(id)s", {"id": scan_id})
        if row and row["state"] not in ("queued", "running"):
            return str(row["state"])
        time.sleep(0.5)
    raise TimeoutError(f"scan {scan_id} still running after {timeout_s}s")
