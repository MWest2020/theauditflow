"""Token allowances: what an offer may use in tokens, across all its scans (price page: "tegoed").

Offers are capped on tokens, not on the number of scans. The operator grants tokens to a workspace
(`theauditflow allowance`): the one-off scan's allowance (valid six months), a subscription's monthly
allowance (granted on the first scan of a calendar month, valid for that month and two more, so unused
tokens roll over two months), a top-up (twelve months), or tokens given back after a scan that failed on
our side. Every model call that was not answered from the cache uses tokens; usage is taken from the
grant that expires first among those valid at that moment.

A workspace without any grant is not metered by allowance: trial, own-key and open-source workspaces
keep only the per-scan budget of their plan (src/theauditflow/plans.py). With grants, a scan's budget is
the smaller of the two; when the allowance runs out during a scan, the rest of the requirements end as
`not_assessed: budget_exhausted` and the scan ends `partial`, and a later scan reuses everything already
read (cached answers cost nothing).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from theauditflow.db import Database, Tx

GRANT_KINDS = ("scan", "monthly", "topup", "refund", "adjust")
VALID_DAYS = {"scan": 183, "topup": 365, "refund": 183, "adjust": 365}
MONTHLY_ROLLOVER_MONTHS = 2  # a month's allowance stays usable for two more months


@dataclass(frozen=True)
class Grant:
    id: int
    kind: str
    tokens: int
    granted_at: datetime
    valid_until: datetime
    left: int


@dataclass(frozen=True)
class Balance:
    metered: bool  # False: no grants, so no allowance applies
    remaining: int  # tokens still usable now
    used: int  # tokens used since the first grant
    unmetered_use: int  # usage at a moment no grant covered (before a grant, or after all ran out)
    grants: tuple[Grant, ...]


def _add_months(day: datetime, months: int) -> datetime:
    y, m = divmod(day.month - 1 + months, 12)
    return day.replace(year=day.year + y, month=m + 1, day=1, hour=0, minute=0, second=0, microsecond=0)


def balance(tx: Tx, now: datetime | None = None) -> Balance:
    now = now or datetime.now(UTC)
    rows = tx.all(
        "select id, kind, tokens, granted_at, valid_until from token_grant where workspace_id = %(ws)s "
        "order by valid_until, granted_at, id"
    )
    if not rows:
        return Balance(False, 0, 0, 0, ())
    left = {r["id"]: int(r["tokens"]) for r in rows}
    usage = tx.all(
        "select date_trunc('minute', at) as at, sum(input_tokens + output_tokens) as n from llm_call "
        "where workspace_id = %(ws)s and not cached and at >= %(since)s group by 1 order by 1",
        {"since": min(r["granted_at"] for r in rows)},
    )
    used = unmetered = 0
    for u in usage:
        need = int(u["n"])
        used += need
        for r in rows:  # earliest expiry first
            if need == 0:
                break
            if r["granted_at"] <= u["at"] + timedelta(minutes=1) and u["at"] < r["valid_until"] and left[r["id"]] > 0:
                take = min(need, left[r["id"]])
                left[r["id"]] -= take
                need -= take
        unmetered += need
    grants = tuple(
        Grant(r["id"], r["kind"], int(r["tokens"]), r["granted_at"], r["valid_until"], left[r["id"]]) for r in rows
    )
    remaining = sum(g.left for g in grants if g.granted_at <= now < g.valid_until)
    return Balance(True, remaining, used, unmetered, grants)


def grant(
    tx: Tx,
    kind: str,
    tokens: int,
    note: str = "",
    valid_until: datetime | None = None,
    now: datetime | None = None,
    by: str = "operator",
) -> int:
    if kind not in GRANT_KINDS:
        raise ValueError(f"kind must be one of {', '.join(GRANT_KINDS)}")
    if tokens < 1:
        raise ValueError("tokens must be at least 1")
    now = now or datetime.now(UTC)
    if valid_until is None:
        if kind == "monthly":
            valid_until = _add_months(now, MONTHLY_ROLLOVER_MONTHS + 1)
        else:
            valid_until = now + timedelta(days=VALID_DAYS[kind])
    row = tx.one(
        "insert into token_grant (workspace_id, kind, tokens, granted_at, valid_until, note, granted_by) "
        "values (%(ws)s, %(k)s, %(t)s, %(at)s, %(until)s, %(note)s, %(by)s) returning id",
        {"k": kind, "t": tokens, "at": now, "until": valid_until, "note": note, "by": by},
    )
    assert row is not None
    return int(row["id"])


def ensure_monthly(db: Database, ws: uuid.UUID, now: datetime | None = None) -> int | None:
    """A subscription's allowance for the current calendar month, granted once (at the first scan of the
    month, or by the worker's daily round). Returns the new grant's id, or None when there is nothing to do."""
    now = now or datetime.now(UTC)
    with db.global_tx() as conn:
        row = conn.execute("select monthly_tokens from workspace where id = %s", [ws]).fetchone()
    if row is None or row["monthly_tokens"] is None:
        return None
    month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    with db.tx(ws) as tx:
        tx.execute("select pg_advisory_xact_lock(hashtext(%(ws)s::text))")
        done = tx.one(
            "select 1 from token_grant where workspace_id = %(ws)s and kind = 'monthly' and granted_at >= %(m)s",
            {"m": month},
        )
        if done is not None:
            return None
        return grant(tx, "monthly", int(row["monthly_tokens"]), f"allowance for {month:%Y-%m}", now=now, by="system")


def set_monthly(db: Database, ws: uuid.UUID, tokens: int | None) -> bool:
    """Operator only. None stops the monthly allowance (grants already made stay until they expire)."""
    if tokens is not None and tokens < 1:
        raise ValueError("monthly tokens must be at least 1")
    with db.global_tx() as conn:
        return conn.execute("update workspace set monthly_tokens = %s where id = %s", [tokens, ws]).rowcount == 1
