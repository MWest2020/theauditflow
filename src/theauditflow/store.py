"""What the API and the worker read and write in PostgreSQL. Every call takes a workspace id.

Decisions and events are insert-only (a trigger refuses UPDATE and DELETE). Scans add rows; a new scan
never replaces an older scan's results.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psycopg
import yaml

from theauditflow.allowance import balance, ensure_monthly
from theauditflow.config import AuthMode, Settings
from theauditflow.connectors import ConfiguredSource
from theauditflow.db import Database, Tx, jsonb
from theauditflow.decisions import CONFIRMATION, PRIMARY, DecisionLog, Row, TargetType
from theauditflow.plans import Plan, budget_for, get_workspace_plan

# The demo's one workspace and audit (design: one seeded workspace).
DEMO_WORKSPACE = uuid.UUID("6f1c2b1e-0d3a-4c55-9a51-000000000000")
DEMO_WORKSPACE_NAME = "Noordwal Demo B.V."
ACTIVE = ("queued", "running")


class ActiveScan(Exception):
    def __init__(self, scan_id: str) -> None:
        super().__init__(scan_id)
        self.scan_id = scan_id


class AllowanceExhausted(Exception):
    """The workspace's token allowance is used up: a top-up or next month's allowance is needed."""


@dataclass(frozen=True)
class Audit:
    id: uuid.UUID
    name: str
    scope: dict[str, list[str]]  # pack id -> clauses in scope


def sample_scope(sample_dir: Path) -> tuple[uuid.UUID, dict[str, list[str]]]:
    raw = yaml.safe_load((sample_dir / "sample.yaml").read_text(encoding="utf-8"))
    return uuid.UUID(raw["audit_id"]), {std["pack"]: list(std["requirements"]) for std in raw["standards"]}


def seed(db: Database, settings: Settings, sources: Sequence[ConfiguredSource]) -> Audit:
    """Create the demo workspace and audit when missing, register the configured sources, and make the
    addresses in DEMO_WORKSPACE_OWNERS its owners (each linked to a person at their first sign-in)."""
    audit_id, _ = sample_scope(settings.sample_dir)
    with db.global_tx() as conn:
        conn.execute(
            "insert into workspace (id, name) values (%s, %s) on conflict (id) do nothing",
            [DEMO_WORKSPACE, DEMO_WORKSPACE_NAME],
        )
    audit = prepare_workspace(db, DEMO_WORKSPACE, settings, sources, audit_id)
    from theauditflow.identity import ensure_owners

    owners = settings.demo_owner_list()
    if settings.auth_mode is AuthMode.PASSWORD:  # local development: the one shared login owns the demo
        owners.append("demo")
    ensure_owners(db, DEMO_WORKSPACE, owners)
    return audit


def prepare_workspace(
    db: Database,
    ws: uuid.UUID,
    settings: Settings,
    sources: Sequence[ConfiguredSource],
    audit_id: uuid.UUID | None = None,
) -> Audit:
    """The workspace's audit (the demo scope) and its sources. Idempotent."""
    _, scope = sample_scope(settings.sample_dir)
    with db.tx(ws) as tx:
        existing = tx.one("select id from audit where workspace_id = %(ws)s order by created_at limit 1")
        aid = existing["id"] if existing else (audit_id or uuid.uuid4())
        tx.execute(
            "insert into audit (workspace_id, id, name, scope) values (%(ws)s, %(id)s, %(name)s, %(scope)s) "
            "on conflict (workspace_id, id) do update set scope = excluded.scope where not audit.scope_custom",
            {"id": aid, "name": "Demo audit", "scope": jsonb(scope)},
        )
        for pos, src in enumerate(sources):
            tx.execute(
                "insert into source (workspace_id, id, kind, label, position) "
                "values (%(ws)s, %(id)s, %(kind)s, %(label)s, %(pos)s) "
                "on conflict (workspace_id, id) do update set label = excluded.label, position = excluded.position",
                {"id": src.id, "kind": src.kind, "label": src.label, "pos": pos},
            )
        row = tx.one("select scope from audit where workspace_id = %(ws)s and id = %(id)s", {"id": aid})
    return Audit(aid, "Demo audit", row["scope"] if row else scope)


def set_scope(tx: Tx, scope: dict[str, list[str]] | None, sample_dir: Path) -> Audit:
    """The operator's scope for the workspace's audit (`theauditflow scope`); None goes back to the demo
    scope. Validated against the packs by the caller."""
    audit = get_audit(tx)
    new = scope if scope is not None else sample_scope(sample_dir)[1]
    tx.execute(
        "update audit set scope = %(scope)s, scope_custom = %(custom)s where workspace_id = %(ws)s and id = %(id)s",
        {"scope": jsonb(new), "custom": scope is not None, "id": audit.id},
    )
    return Audit(audit.id, audit.name, new)


def get_audit(tx: Tx) -> Audit:
    row = tx.one("select id, name, scope from audit where workspace_id = %(ws)s order by created_at limit 1")
    if row is None:
        raise LookupError("no audit; run `theauditflow migrate`")
    return Audit(row["id"], row["name"], row["scope"])


def event(
    tx: Tx,
    actor: str,
    action: str,
    object_type: str,
    object_id: str,
    outcome: str = "ok",
    *,
    actor_id: uuid.UUID | None = None,
    request_id: str | None = None,
) -> None:
    """One audit-log row: fixed codes and ids only, never content (event-log spec)."""
    tx.execute(
        "insert into event (workspace_id, actor, actor_id, action, object_type, object_id, outcome, request_id) "
        "values (%(ws)s, %(actor)s, %(aid)s, %(action)s, %(ot)s, %(oid)s, %(outcome)s, %(rid)s)",
        {
            "actor": actor,
            "aid": actor_id,
            "action": action,
            "ot": object_type,
            "oid": object_id,
            "outcome": outcome,
            "rid": request_id,
        },
    )


def record(db: Database, ws: uuid.UUID, actor: str, action: str, object_type: str, object_id: str, **kw: Any) -> None:
    with db.tx(ws) as tx:
        event(tx, actor, action, object_type, object_id, **kw)


# --- decisions ------------------------------------------------------------------------------------


class DbDecisionLog(DecisionLog):
    """The append-only log in PostgreSQL. `load()` reads it once per overview build."""

    def __init__(self, db: Database, workspace_id: uuid.UUID) -> None:
        super().__init__()
        self.db, self.workspace_id = db, workspace_id

    def load(self) -> DbDecisionLog:
        with self.db.tx(self.workspace_id) as tx:
            rows = tx.all(
                "select target_type, target_key, field, value, note, actor, at, basis from decision "
                "where workspace_id = %(ws)s order by id"
            )
        fresh = DbDecisionLog(self.db, self.workspace_id)
        fresh.rows = [
            Row(
                r["target_type"],
                r["target_key"],
                r["field"],
                r["value"],
                r["note"],
                r["actor"],
                _ts(r["at"]),
                r["basis"] or "",
            )
            for r in rows
        ]
        return fresh

    def add(
        self,
        target_type: TargetType,
        target_key: str,
        field_name: str,
        value: str | None,
        note: str,
        actor: str,
        *,
        basis: str = "",
        actor_id: uuid.UUID | None = None,
    ) -> Row:
        action = {CONFIRMATION: f"confirmation.{target_type}", PRIMARY: "document.primary"}.get(
            field_name, f"decision.{field_name}"
        )
        with self.db.tx(self.workspace_id) as tx:
            got = tx.one(
                "insert into decision (workspace_id, target_type, target_key, field, value, note, actor, actor_id, "
                "basis) values (%(ws)s, %(tt)s, %(tk)s, %(f)s, %(v)s, %(n)s, %(a)s, %(aid)s, %(b)s) returning at",
                {
                    "tt": target_type,
                    "tk": target_key,
                    "f": field_name,
                    "v": value,
                    "n": note,
                    "a": actor,
                    "aid": actor_id,
                    "b": basis or None,
                },
            )
            event(tx, actor, action, target_type, target_key, actor_id=actor_id)
        row = Row(target_type, target_key, field_name, value, note, actor, _ts(got["at"] if got else None), basis)
        self.rows.append(row)
        return row

    def version(self) -> int:
        with self.db.tx(self.workspace_id) as tx:
            got = tx.one("select coalesce(max(id), 0) as v from decision where workspace_id = %(ws)s")
        return int(got["v"]) if got else 0


def _ts(at: datetime | None) -> str:
    return (at or datetime.now(UTC)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- scans ----------------------------------------------------------------------------------------


class ScanRefused(Exception):
    """A scan or model step that cannot start; `code` is the problem code the API returns (409)."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code, self.detail = code, detail


def _scan_budget(db: Database, ws: uuid.UUID, settings: Settings) -> tuple[int, bool]:
    """The scan's token budget from the workspace's plan, cut by what is left of its allowance."""
    wp = get_workspace_plan(db, ws)
    plan = wp.plan if wp else Plan.TRIAL
    budget = budget_for(plan, wp.token_budget if wp else None, settings.plan_budgets(), settings.token_budget)
    # Offers are capped on tokens across scans (src/theauditflow/allowance.py): with an allowance, the
    # scan may use at most what is left of it, and stops cleanly when that runs out.
    ensure_monthly(db, ws)
    with db.tx(ws) as tx:
        allowance = balance(tx)
    if allowance.metered and allowance.remaining <= 0:
        raise AllowanceExhausted(str(ws))
    limited = allowance.metered and allowance.remaining < budget
    return (allowance.remaining if limited else budget), limited


def check_masking_choice(db: Database, ws: uuid.UUID, settings: Settings, choice: str | None) -> None:
    """The per-scan masking choice never lowers the owner's setting (ADR 0014, addendum), and masking can
    only be chosen where the instance can mask."""
    from theauditflow.masking import store as masking_store
    from theauditflow.masking.apply import available

    if choice == "off" and masking_store.is_enabled(db, ws):
        raise ScanRefused("masking_required", "The owner has switched masking on for this workspace.")
    if choice == "on" and not available(settings):
        raise ScanRefused("masking_unavailable", "This instance cannot mask: no masking key or no recogniser.")


def _check_monthly(db: Database, settings: Settings) -> None:
    from theauditflow.spend import MonthlyBudgetReached, check_budget

    try:
        check_budget(db, str(settings.llm_provider), settings.llm_monthly_budget_usd)
    except MonthlyBudgetReached:  # the amounts span every workspace: they stay with the operator (`spend`)
        raise ScanRefused(
            "monthly_budget", "This instance's monthly model budget is used up; model steps resume next month."
        ) from None


def start_scan(
    db: Database,
    ws: uuid.UUID,
    settings: Settings,
    audit: Audit,
    sources: Sequence[ConfiguredSource],
    actor: str,
    provider: str,
    actor_id: uuid.UUID | None = None,
    mode: str = "full",
    masking_choice: str | None = None,
    cache_salt: str | None = None,
    batch: bool = False,
) -> uuid.UUID:
    """Insert a scan and one job per source. Raises ActiveScan when one is queued or running.

    `mode` `full` reads and calls the model; `ingest` reads only and ends `ingested`, and the model step
    is started later (`request_model_step`), with its own masking choice. The scan's token budget comes
    from the workspace's plan (src/theauditflow/plans.py). `cache_salt` replaces the instance's
    LLM_CACHE_SALT for this scan's model answers (the evaluation: every run asks the model again). `batch`
    leaves the scan's jobs to the evaluation's own process (src/theauditflow/worker/queue.py)."""
    if mode not in ("full", "ingest"):
        raise ValueError(f"unknown scan mode {mode}")
    if mode == "ingest":
        masking_choice = None  # chosen at the model step
    else:
        check_masking_choice(db, ws, settings, masking_choice)
        _check_monthly(db, settings)
    scan_id = uuid.uuid4()
    budget, limited = _scan_budget(db, ws, settings)
    try:
        with db.tx(ws) as tx:
            tx.execute(
                "insert into scan (workspace_id, id, audit_id, state, step, provider, data_class, started_by, "
                "token_budget, allowance_limited, mode, masking_choice, cache_salt) values (%(ws)s, %(id)s, %(audit)s, "
                "'queued', 'queued', %(provider)s, %(dc)s, %(actor)s, %(budget)s, %(limited)s, %(mode)s, %(mc)s, "
                "%(salt)s)",
                {
                    "id": scan_id,
                    "audit": audit.id,
                    "provider": provider,
                    "dc": str(settings.data_class),
                    "actor": actor,
                    "budget": budget,
                    "limited": limited,
                    "mode": mode,
                    "mc": masking_choice,
                    "salt": cache_salt,
                },
            )
            for src in sources:
                tx.execute(
                    "insert into scan_source (workspace_id, scan_id, source_id, state) "
                    "values (%(ws)s, %(scan)s, %(src)s, 'queued')",
                    {"scan": scan_id, "src": src.id},
                )
                tx.execute(
                    "insert into job (id, workspace_id, scan_id, kind, source_id, state, batch) "
                    "values (%(id)s, %(ws)s, %(scan)s, 'source', %(src)s, 'queued', %(b)s)",
                    {"id": uuid.uuid4(), "scan": scan_id, "src": src.id, "b": batch},
                )
            if not sources:
                tx.execute(
                    "insert into job (id, workspace_id, scan_id, kind, state, batch) "
                    "values (%(id)s, %(ws)s, %(scan)s, 'analyse', 'queued', %(b)s)",
                    {"id": uuid.uuid4(), "scan": scan_id, "b": batch},
                )
            event(tx, actor, "scan.start" if mode == "full" else "scan.ingest", "scan", str(scan_id), actor_id=actor_id)
    except psycopg.errors.UniqueViolation:
        active = active_scan(db, ws)
        raise ActiveScan(str(active or "")) from None
    return scan_id


def request_model_step(
    db: Database,
    ws: uuid.UUID,
    settings: Settings,
    scan_id: uuid.UUID,
    actor: str,
    masking_choice: str | None,
    actor_id: uuid.UUID | None = None,
) -> None:
    """Start the model step of the workspace's latest scan, when it was ingested without a model: the
    scan is queued again and a `model` job runs the model roles on the passages the ingest stored."""
    with db.tx(ws) as tx:
        scan = tx.one(
            "select id, state, estimate_tokens from scan where workspace_id = %(ws)s and id = %(id)s", {"id": scan_id}
        )
        newest = tx.one("select id from scan where workspace_id = %(ws)s order by started_at desc limit 1")
    if scan is None:
        raise LookupError(str(scan_id))
    if scan["state"] != "ingested":
        raise ScanRefused("not_ingested", "Only a scan that was ingested without a model can get its model step.")
    if newest is None or newest["id"] != scan_id:
        raise ScanRefused("not_latest", "A newer scan exists; start the model step on that one.")
    check_masking_choice(db, ws, settings, masking_choice)
    _check_monthly(db, settings)
    budget, limited = _scan_budget(db, ws, settings)
    # Refused here rather than in the worker, so the scan stays `ingested` and can get its step later.
    if scan["estimate_tokens"] is not None and scan["estimate_tokens"] > budget and not limited:
        raise ScanRefused(
            "over_budget", f"The model step needs about {scan['estimate_tokens']} tokens; the budget is {budget}."
        )
    try:
        with db.tx(ws) as tx:
            # The ingest's masking preview and its `mask` progress go: the model step writes its own report,
            # and an unmasked step must not keep saying that nothing was sent.
            changed = tx.execute(
                "update scan set state = 'queued', step = 'queued', reason = null, finished_at = null, "
                "masking = null, progress = progress - 'mask', "
                "model_requested_at = now(), model_requested_by = %(actor)s, masking_choice = %(mc)s, "
                "token_budget = %(budget)s, allowance_limited = %(limited)s "
                "where workspace_id = %(ws)s and id = %(id)s and state = 'ingested'",
                {"id": scan_id, "actor": actor, "mc": masking_choice, "budget": budget, "limited": limited},
            )
            if changed != 1:
                raise ScanRefused("not_ingested", "The scan is no longer waiting for its model step.")
            tx.execute(
                "insert into job (id, workspace_id, scan_id, kind, state) "
                "values (%(id)s, %(ws)s, %(scan)s, 'model', 'queued')",
                {"id": uuid.uuid4(), "scan": scan_id},
            )
            event(tx, actor, "scan.model_step", "scan", str(scan_id), actor_id=actor_id)
    except psycopg.errors.UniqueViolation:
        active = active_scan(db, ws)
        raise ActiveScan(str(active or "")) from None


def active_scan(db: Database, ws: uuid.UUID) -> uuid.UUID | None:
    with db.tx(ws) as tx:
        row = tx.one("select id from scan where workspace_id = %(ws)s and state in ('queued', 'running')")
    return row["id"] if row else None


def scan_status(db: Database, ws: uuid.UUID, scan_id: uuid.UUID) -> dict[str, Any] | None:
    with db.tx(ws) as tx:
        scan = tx.one("select * from scan where workspace_id = %(ws)s and id = %(id)s", {"id": scan_id})
        if scan is None:
            return None
        sources = tx.all(
            "select ss.source_id, s.label, s.kind, ss.state, ss.check_ok, ss.stop_code from scan_source ss "
            "join source s on s.workspace_id = ss.workspace_id and s.id = ss.source_id "
            "where ss.workspace_id = %(ws)s and ss.scan_id = %(id)s order by s.position",
            {"id": scan_id},
        )
        docs = tx.all(
            "select sd.document_id, d.source_id, d.path, d.name, sd.status, sd.skip_reason, sd.detail, sd.is_primary, "
            "sd.duplicate_group "
            "from scan_document sd join document d on d.workspace_id = sd.workspace_id and d.id = sd.document_id "
            "where sd.workspace_id = %(ws)s and sd.scan_id = %(id)s order by d.source_id, d.path",
            {"id": scan_id},
        )
        usage = tx.one(
            "select count(*) filter (where not cached) as calls, count(*) filter (where cached) as cached, "
            "coalesce(sum(input_tokens) filter (where not cached), 0) as tin, "
            "coalesce(sum(output_tokens) filter (where not cached), 0) as tout, "
            "coalesce(sum(cache_read_tokens), 0) as cache_read, coalesce(sum(cache_write_tokens), 0) as cache_write, "
            "count(*) filter (where outcome <> 'ok') as failed, coalesce(sum(cost_usd), 0) as usd from llm_call "
            "where workspace_id = %(ws)s and scan_id = %(id)s",
            {"id": scan_id},
        )
        models = tx.all(
            "select role, min(model_id) as model_id from llm_call where workspace_id = %(ws)s and scan_id = %(id)s "
            "and outcome = 'ok' group by role",
            {"id": scan_id},
        )
        ready = tx.all(
            "select requirement_key from proposal where workspace_id = %(ws)s and scan_id = %(id)s", {"id": scan_id}
        )
    keys = {r["requirement_key"] for r in ready}
    done = sum(1 for c in scan["chapters"] or [] if keys.issuperset(c["keys"]))
    return {
        "scan": scan,
        "sources": sources,
        "documents": docs,
        "usage": usage,
        "models": models,
        "chapters_ready": done,
    }


def scan_chapters(db: Database, ws: uuid.UUID, scan_id: uuid.UUID) -> dict[str, Any] | None:
    """The scan's chapters in triage order, each with its proposals once the whole chapter is stored.
    Quotes come back as the passage's own characters; the worker verified them before storing."""
    q = {"id": scan_id}
    with db.tx(ws) as tx:
        scan = tx.one("select id, state, chapters from scan where workspace_id = %(ws)s and id = %(id)s", q)
        if scan is None:
            return None
        proposals = {
            r["requirement_key"]: r
            for r in tx.all(
                "select requirement_key, state, reason_code, basis, rationale from proposal "
                "where workspace_id = %(ws)s and scan_id = %(id)s",
                q,
            )
        }
        quotes: dict[str, list[dict[str, Any]]] = {}
        for r in tx.all(
            "select r.requirement_key, d.id as document_id, d.name as document_name, p.label as anchor, "
            "substr(p.text, (q.v->>'start')::int + 1, (q.v->>'end')::int - (q.v->>'start')::int) as text "
            "from proposal r cross join lateral jsonb_array_elements(r.quotes) with ordinality as q(v, n) "
            "join passage p on p.workspace_id = r.workspace_id and p.version_id = (q.v->>'version_id')::uuid "
            "and p.ordinal = (q.v->>'ordinal')::int "
            "join document d on d.workspace_id = r.workspace_id and d.id = q.v->>'document_id' "
            "where r.workspace_id = %(ws)s and r.scan_id = %(id)s order by r.requirement_key, q.n",
            q,
        ):
            quotes.setdefault(r["requirement_key"], []).append(r)
    chapters = []
    for c in scan["chapters"] or []:
        ready = all(k in proposals for k in c["keys"])
        findings = [{**proposals[k], "quotes": quotes.get(k, [])} for k in c["keys"]] if ready else []
        chapters.append({**c, "ready": ready, "findings": findings})
    return {"id": scan["id"], "state": scan["state"], "chapters": chapters}


def latest_scan(db: Database, ws: uuid.UUID, finished_only: bool = True) -> dict[str, Any] | None:
    # An ingested scan has no model results: the overview keeps the last analysed scan; the scan panel
    # (finished_only=False) shows the ingested one, waiting for its model step.
    states = (
        ("succeeded", "partial")
        if finished_only
        else ("queued", "running", "ingested", "succeeded", "partial", "failed")
    )
    with db.tx(ws) as tx:
        return tx.one(
            "select * from scan where workspace_id = %(ws)s and state = any(%(states)s) "
            "order by started_at desc limit 1",
            {"states": list(states)},
        )


def set_scan(tx: Tx, scan_id: uuid.UUID, **fields: Any) -> None:
    allowed = {"state", "reason", "step", "progress", "prompt_versions", "finished_at", "estimate_tokens", "chapters"}
    if not fields or set(fields) - allowed:
        raise ValueError(f"unknown scan fields: {set(fields) - allowed}")
    sets = ", ".join(f"{k} = %({k})s" for k in fields)
    values = {k: jsonb(v) if isinstance(v, dict | list) else v for k, v in fields.items()}
    tx.execute(f"update scan set {sets} where workspace_id = %(ws)s and id = %(id)s", {**values, "id": scan_id})  # noqa: S608 - fixed column names


def progress(tx: Tx, scan_id: uuid.UUID, step: str, done: int, total: int) -> None:
    tx.execute(
        "update scan set step = %(step)s, progress = progress || jsonb_build_object(%(step)s::text, "
        "jsonb_build_object('done', %(done)s::int, 'total', %(total)s::int)) "
        "where workspace_id = %(ws)s and id = %(id)s",
        {"id": scan_id, "step": step, "done": done, "total": total},
    )


# Kept when a workspace is deleted: the workspace row itself (renamed; events point at it) and the event
# log, which holds who did what and never content, and has its own retention floor in the database.
KEPT_ON_DELETE = frozenset({"workspace", "event"})


def _tenant_tables_children_first(tx: Tx) -> list[str]:
    """Every table with a workspace_id column, ordered so a table comes before the tables it references."""
    tables = [
        r["table_name"]
        for r in tx.all(
            "select table_name from information_schema.columns where table_schema = current_schema() "
            "and column_name = 'workspace_id' order by table_name"
        )
    ]
    refs: dict[str, set[str]] = {t: set() for t in tables}
    for r in tx.all(
        "select c.conrelid::regclass::text as child, c.confrelid::regclass::text as parent from pg_constraint c "
        "where c.contype = 'f' and c.connamespace = current_schema()::regnamespace"
    ):
        if r["child"] in refs and r["parent"] in refs and r["child"] != r["parent"]:
            refs[r["child"]].add(r["parent"])
    ordered: list[str] = []
    remaining = dict(refs)
    while remaining:  # repeatedly take the tables no remaining table references
        free = sorted(t for t in remaining if not any(t in deps for u, deps in remaining.items() if u != t))
        if not free:
            raise RuntimeError(f"cyclic references between {sorted(remaining)}")
        ordered += free
        for t in free:
            del remaining[t]
    return ordered


def delete_workspace(db: Database, ws: uuid.UUID, really: bool) -> dict[str, int]:
    """Delete everything one workspace holds (deletion on request, or at the end of a contract): sources,
    documents and their text, scans, findings, decisions, model answers, members, style. Returns the rows
    per table; with `really` false it only counts. The event log stays until its own retention ends."""
    counts: dict[str, int] = {}
    with db.tx(ws) as tx:
        tx.execute("select set_config('app.workspace_delete', %(ws)s::text, true)")
        for table in _tenant_tables_children_first(tx):
            if table in KEPT_ON_DELETE or table == "job":
                continue
            if really:
                counts[table] = tx.execute(f"delete from {table} where workspace_id = %(ws)s")  # noqa: S608
            else:
                row = tx.one(f"select count(*) as n from {table} where workspace_id = %(ws)s")  # noqa: S608
                counts[table] = int(row["n"]) if row else 0
    with db.global_tx() as conn:
        if really:
            counts["job"] = conn.execute("delete from job where workspace_id = %s", [ws]).rowcount
            conn.execute("update workspace set name = 'Deleted workspace' where id = %s", [ws])
        else:
            row = conn.execute("select count(*) as n from job where workspace_id = %s", [ws]).fetchone()
            counts["job"] = int(row["n"]) if row else 0
    return counts
