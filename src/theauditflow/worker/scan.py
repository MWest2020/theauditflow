"""The two kinds of scan job (design: scan pipeline).

- `source`: one per configured source: check, list, fetch into memory, hash, extract, store passages,
  drop the bytes. Same bytes and extractor version as before: the stored version is reused.
- `analyse`: one per scan, once every source job has ended: dedup, claims, landscape, contradictions,
  triage, prepare; then the scan is closed as succeeded, partial or failed.

Both are idempotent: a retried job redoes its work from stored versions and cached model answers.
"""

from __future__ import annotations

import hashlib
import json
import threading
import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import replace
from decimal import Decimal
from typing import Any

from theauditflow import spend
from theauditflow.analysis import pipeline as pl
from theauditflow.analysis.dedup import DocText, apply_primary_choices, find_groups, text_sha256
from theauditflow.analysis.prefilter import Bm25Index
from theauditflow.analysis.states import Basis, State
from theauditflow.config import Settings
from theauditflow.connectors import ConfiguredSource
from theauditflow.connectors.base import FetchFailed, SkipReason, SourceStopped
from theauditflow.db import Database, Tx, jsonb
from theauditflow.extract import EXTRACTOR_VERSION, addresses_model, extract_isolated, kind_of
from theauditflow.llm.port import (
    PLAIN,
    Billing,
    LlmError,
    LlmFailure,
    LlmProvider,
    LlmRequest,
    MaskingRefused,
    correction_note,
)
from theauditflow.masking import store as masking_store
from theauditflow.masking.apply import available, detector_from_settings, key_for, mask_inputs
from theauditflow.masking.detector import Detector, MaskingUnavailable
from theauditflow.masking.guard import GuardedProvider
from theauditflow.masking.mask import Masker, MaskingCollision
from theauditflow.packs.loader import Pack
from theauditflow.prompts import Prompt, versions
from theauditflow.store import get_audit, progress, set_scan


def document_id(source_id: str, native_id: str) -> str:
    return "d" + hashlib.sha256(f"{source_id}\x00{native_id}".encode()).hexdigest()[:10]


# --- source job -----------------------------------------------------------------------------------


def run_source(db: Database, ws: uuid.UUID, scan_id: uuid.UUID, src: ConfiguredSource) -> None:
    with db.tx(ws) as tx:
        set_scan(tx, scan_id, state="running", step="sync")
        tx.execute(
            "update scan_source set state = 'running' where workspace_id = %(ws)s and scan_id = %(s)s "
            "and source_id = %(src)s",
            {"s": scan_id, "src": src.id},
        )
    check = src.connector.check()
    stop: str | None = None if check.ok else str(check.error or "unreachable")
    entries = []
    if stop is None:
        try:
            entries = list(src.connector.list())
        except SourceStopped as exc:
            stop = str(exc.code)
    with db.tx(ws) as tx:
        tx.execute(
            "update scan_source set check_ok = %(ok)s, can_write = %(cw)s, stop_code = %(stop)s, "
            "warnings = %(w)s where workspace_id = %(ws)s and scan_id = %(s)s and source_id = %(src)s",
            {
                "ok": check.ok,
                "cw": check.can_write,
                "stop": stop,
                "w": jsonb(list(check.warnings)),
                "s": scan_id,
                "src": src.id,
            },
        )
        for e in entries:
            did = document_id(src.id, e.native_id)
            tx.execute(
                "insert into document (workspace_id, id, source_id, native_id, path, name, media_type, size, "
                "modified, author, revision) values (%(ws)s, %(id)s, %(src)s, %(nid)s, %(path)s, %(name)s, %(mt)s, "
                "%(size)s, %(mod)s, %(author)s, %(rev)s) on conflict (workspace_id, id) do update set "
                "path = excluded.path, name = excluded.name, media_type = excluded.media_type, size = excluded.size, "
                "modified = excluded.modified, author = excluded.author, revision = excluded.revision",
                {
                    "id": did,
                    "src": src.id,
                    "nid": e.native_id,
                    "path": e.path,
                    "name": e.name,
                    "mt": e.media_type,
                    "size": e.size,
                    "mod": e.modified,
                    "author": e.author,
                    "rev": e.revision,
                },
            )
            # A type no extractor reads is not fetched at all.
            skip = e.skip or (SkipReason.UNSUPPORTED_TYPE if kind_of(e.name, e.media_type) is None else None)
            tx.execute(
                "insert into scan_document (workspace_id, scan_id, document_id, status, skip_reason, detail) "
                "values (%(ws)s, %(s)s, %(d)s, %(st)s, %(r)s, %(det)s) on conflict do nothing",
                {
                    "s": scan_id,
                    "d": did,
                    "st": "skipped" if skip else "queued",
                    "r": skip,
                    "det": e.media_type if skip is SkipReason.UNSUPPORTED_TYPE else None,
                },
            )
    done = 0
    for e in entries:
        done += 1
        if e.skip is not None or kind_of(e.name, e.media_type) is None:
            continue
        did = document_id(src.id, e.native_id)
        _read_document(db, ws, scan_id, src, e, did)
        with db.tx(ws) as tx:
            _bump_extract(tx, scan_id)
    with db.tx(ws) as tx:
        tx.execute(
            "update scan_source set state = %(st)s where workspace_id = %(ws)s and scan_id = %(s)s "
            "and source_id = %(src)s",
            {"st": "failed" if stop else "done", "s": scan_id, "src": src.id},
        )


def _bump_extract(tx: Tx, scan_id: uuid.UUID) -> None:
    row = tx.one(
        "select count(*) filter (where status not in ('queued', 'reading')) as done, count(*) as total "
        "from scan_document where workspace_id = %(ws)s and scan_id = %(s)s",
        {"s": scan_id},
    )
    if row:
        progress(tx, scan_id, "extract", int(row["done"]), int(row["total"]))


def _read_document(db: Database, ws: uuid.UUID, scan_id: uuid.UUID, src: ConfiguredSource, e: Any, did: str) -> None:
    with db.tx(ws) as tx:
        tx.execute(
            "update scan_document set status = 'reading' where workspace_id = %(ws)s and scan_id = %(s)s "
            "and document_id = %(d)s",
            {"s": scan_id, "d": did},
        )
    try:
        data = src.connector.fetch(e)
    except FetchFailed as exc:
        _doc_status(db, ws, scan_id, did, None, "skipped", str(exc.reason), exc.detail[:300])
        return
    except SourceStopped as exc:
        _doc_status(db, ws, scan_id, did, None, "failed", str(SkipReason.FETCH_ERROR), str(exc)[:300])
        return
    digest = hashlib.sha256(data).hexdigest()
    with db.tx(ws) as tx:
        known = tx.one(
            "select id, status, skip_reason, detail, properties from document_version where workspace_id = %(ws)s "
            "and document_id = %(d)s and bytes_sha256 = %(h)s and extractor_version = %(v)s",
            {"d": did, "h": digest, "v": EXTRACTOR_VERSION},
        )
        if known is not None:
            _apply_properties(tx, did, known["properties"])
    if known is not None:
        del data
        _doc_status(db, ws, scan_id, did, known["id"], known["status"], known["skip_reason"], known["detail"] or "")
        return
    result = extract_isolated(e.name, e.media_type, data)
    del data  # the bytes go no further than this function (ADR 0004)
    version_id = uuid.uuid4()
    text = "\n\n".join(p.text for p in result.passages)
    with db.tx(ws) as tx:
        tx.execute(
            "insert into document_version (workspace_id, id, document_id, bytes_sha256, text_sha256, "
            "extractor_version, status, skip_reason, detail, properties) values (%(ws)s, %(id)s, %(d)s, %(h)s, "
            "%(th)s, %(v)s, %(st)s, %(r)s, %(det)s, %(props)s)",
            {
                "id": version_id,
                "d": did,
                "h": digest,
                "th": text_sha256(text) if result.passages else None,
                "v": EXTRACTOR_VERSION,
                "st": result.status,
                "r": result.skip_reason,
                "det": result.detail,
                "props": jsonb(result.properties),
            },
        )
        tx.many(
            "insert into passage (workspace_id, version_id, ordinal, anchor, label, text, addresses_model) "
            "values (%(ws)s, %(v)s, %(o)s, %(a)s, %(l)s, %(t)s, %(am)s)",
            [
                {
                    "v": version_id,
                    "o": p.ordinal,
                    "a": jsonb(p.anchor),
                    "l": p.label,
                    "t": p.text,
                    "am": addresses_model(p.text),
                }
                for p in result.passages
            ],
        )
        _apply_properties(tx, did, result.properties)
    _doc_status(db, ws, scan_id, did, version_id, result.status, result.skip_reason, result.detail)


def _apply_properties(tx: Tx, did: str, props: dict[str, str]) -> None:
    """The document's own properties: its author when the source gave none, and its modified date, because
    the time of a copied or checked-out file says when it was copied, not when the document changed."""
    if props:
        tx.execute(
            "update document set author = coalesce(nullif(author, ''), %(a)s), "
            "modified = coalesce(%(m)s::date, modified) where workspace_id = %(ws)s and id = %(d)s",
            {"a": props.get("author"), "m": props.get("modified"), "d": did},
        )


def _doc_status(
    db: Database,
    ws: uuid.UUID,
    scan_id: uuid.UUID,
    did: str,
    version: uuid.UUID | None,
    status: str,
    reason: str | None,
    detail: str,
) -> None:
    with db.tx(ws) as tx:
        tx.execute(
            "update scan_document set status = %(st)s, skip_reason = %(r)s, detail = %(det)s, version_id = %(v)s "
            "where workspace_id = %(ws)s and scan_id = %(s)s and document_id = %(d)s",
            {"st": status, "r": reason, "det": detail or None, "v": version, "s": scan_id, "d": did},
        )


# --- model calls: cache, budget, retry, record ----------------------------------------------------


class MonthlyBudgetExhausted(pl.BudgetExhausted):
    """The month's billed spend reached LLM_MONTHLY_BUDGET_USD during the scan."""


class DbCaller:
    def __init__(
        self,
        db: Database,
        ws: uuid.UUID,
        scan_id: uuid.UUID,
        provider: LlmProvider,
        settings: Settings,
        budget: int,
        masker: Masker | None = None,
        salt: str | None = None,
    ) -> None:
        self.db, self.ws, self.scan_id, self.provider, self.settings = db, ws, scan_id, provider, settings
        # The scan's own cache salt (the evaluation) or the instance's.
        self.salt = salt if salt is not None else settings.llm_cache_salt
        self.budget = budget
        self.masker = masker
        self.lock = threading.Lock()
        with db.tx(ws) as tx:
            row = tx.one(
                "select coalesce(sum(input_tokens + output_tokens), 0) as used from llm_call "
                "where workspace_id = %(ws)s and scan_id = %(s)s and not cached",
                {"s": scan_id},
            )
        self.used = int(row["used"]) if row else 0
        # Cost (src/theauditflow/spend.py): billed providers only. The month's spend is read once; this
        # caller adds its own calls to it and stops at the cap.
        self.billed = spend.billed(provider.name)
        self.prices = spend.load_prices(settings.prices_file) if self.billed else None
        self.cap = Decimal(str(settings.llm_monthly_budget_usd))
        self.month_base = spend.month_spend(db).usd if self.billed else Decimal(0)
        self.spent = Decimal(0)
        self.monthly_stopped = False
        # A batch has many calls in flight, so they are held against both caps until they are recorded.
        self.batch = bool(getattr(provider, "batch", False))
        self.held_tokens, self.held_usd = 0, Decimal(0)

    def restore(self, text: str, content: str) -> tuple[str, int]:
        """Model text back to the original values, from this request's placeholders (ADR 0014)."""
        if self.masker is None:
            return text, 0
        return self.masker.restore(text, content)

    def confine(self, text: str, content: str) -> str:
        return self.masker.confine(text, content) if self.masker is not None else text

    def _key(self, p: Prompt, content: str) -> str:
        model = self.settings.model_for(str(p.role)) or ""
        body = json.dumps(
            [self.provider.name, model, self.salt, p.version, p.system, p.schema, content], ensure_ascii=False
        )
        return hashlib.sha256(body.encode("utf-8")).hexdigest()

    def __call__(self, p: Prompt, content: str, meta: dict[str, Any], shared: int = 0) -> dict[str, Any]:
        key = self._key(p, content)
        with self.db.tx(self.ws) as tx:
            hit = tx.one(
                "select parsed, model_id from llm_result where workspace_id = %(ws)s and request_sha256 = %(k)s",
                {"k": key},
            )
            if hit is not None:
                self._record(tx, p, hit["model_id"], 0, 0, "end_turn", "ok", cached=True)
                parsed: dict[str, Any] = hit["parsed"]
                return parsed
        if self.masker is not None:  # for the fake providers only: meta never leaves the process
            masker = self.masker
            meta = {**meta, "mask_text": lambda t: masker.mask(t, count=False).masked}
        req = LlmRequest(
            role=p.role,
            system=p.system,
            user_content=content,
            json_schema=p.schema,
            prompt_version=p.version,
            meta=meta,
            shared_chars=shared,
        )
        last: LlmError | None = None
        for _attempt in range(2):  # one retry for a cut-off or schema-failing answer
            try:
                with self._budget(p, content):  # the retry is a paid call too: the caps apply to it
                    res = self.provider.complete(req)
            except MaskingRefused:
                with self.db.tx(self.ws) as tx:
                    self._record(tx, p, "", 0, 0, "masking_refused", "masking_refused")
                raise
            except LlmError as exc:
                last = exc
                with self.lock:
                    self.used += exc.input_tokens + exc.output_tokens
                with self.db.tx(self.ws) as tx:
                    self._record(
                        tx, p, "", exc.input_tokens, exc.output_tokens, str(exc.failure), str(exc.failure), exc.billing
                    )
                if exc.failure not in (LlmFailure.TRUNCATED, LlmFailure.SCHEMA, LlmFailure.TIMEOUT):
                    raise
                # A schema-failing answer is asked again with the check's own errors; the others as they were.
                req = replace(req, correction=correction_note(exc) if exc.failure is LlmFailure.SCHEMA else "")
                continue
            with self.lock:
                self.used += res.input_tokens + res.output_tokens
            with self.db.tx(self.ws) as tx:
                self._record(
                    tx, p, res.model_id, res.input_tokens, res.output_tokens, res.stop_reason, "ok", res.billing
                )
                tx.execute(
                    "insert into llm_result (workspace_id, request_sha256, role, prompt_version, provider, model_id, "
                    "parsed, input_tokens, output_tokens) values (%(ws)s, %(k)s, %(r)s, %(pv)s, %(p)s, %(m)s, "
                    "%(parsed)s, %(ti)s, %(to)s) on conflict do nothing",
                    {
                        "k": key,
                        "r": str(p.role),
                        "pv": p.version,
                        "p": self.provider.name,
                        "m": res.model_id,
                        "parsed": jsonb(res.parsed),
                        "ti": res.input_tokens,
                        "to": res.output_tokens,
                    },
                )
            return res.parsed
        assert last is not None
        raise last

    @contextmanager
    def _budget(self, p: Prompt, content: str) -> Iterator[None]:
        """Refuses a call at either cap; a batch call is held against both while it runs."""
        tokens, usd = 0, Decimal(0)
        if self.batch:
            tin = int((len(p.system) + len(content)) / EST_CHARS_PER_TOKEN)
            tokens, usd = tin + EST_BATCH_OUT, self.cost(str(p.role), "", tin, EST_BATCH_OUT, Billing(batch=True))
        with self.lock:
            if self.used + self.held_tokens + len(content) // 4 > self.budget:
                raise pl.BudgetExhausted(f"{self.used} of {self.budget} tokens used")
            if self.billed and self.month_base + self.spent + self.held_usd >= self.cap:
                self.monthly_stopped = True
                # No amounts in the scan's reason: the month's total spans every workspace.
                raise MonthlyBudgetExhausted("this instance's monthly model budget is used up")
            self.held_tokens += tokens
            self.held_usd += usd
        try:
            yield
        finally:
            with self.lock:
                self.held_tokens -= tokens
                self.held_usd -= usd

    def cost(self, role: str, model: str, tin: int, tout: int, billing: Billing = PLAIN) -> Decimal:
        """List price of one call; a failed call without a model id is priced as the role's model."""
        if self.prices is None or (tin == 0 and tout == 0):
            return Decimal(0)
        return self.prices.cost(model or self.settings.model_for(role) or "", tin, tout, billing)

    def _record(
        self,
        tx: Tx,
        p: Prompt,
        model: str,
        tin: int,
        tout: int,
        stop: str,
        outcome: str,
        billing: Billing = PLAIN,
        cached: bool = False,
    ) -> None:
        usd = Decimal(0) if cached else self.cost(str(p.role), model, tin, tout, billing)
        if usd:
            with self.lock:
                self.spent += usd
            spend.add_call(tx, self.provider.name, usd, tin, tout)
        tx.execute(
            "insert into llm_call (workspace_id, scan_id, role, provider, model_id, prompt_version, input_tokens, "
            "output_tokens, stop_reason, outcome, cached, cost_usd, cache_read_tokens, cache_write_tokens, batch) "
            "values (%(ws)s, %(s)s, %(r)s, %(p)s, %(m)s, %(pv)s, %(ti)s, %(to)s, %(stop)s, %(o)s, %(c)s, %(usd)s, "
            "%(cr)s, %(cw)s, %(b)s)",
            {
                "s": self.scan_id,
                "r": str(p.role),
                "p": self.provider.name,
                "m": model or "-",
                "pv": p.version,
                "ti": tin,
                "to": tout,
                "stop": stop,
                "o": outcome,
                "c": cached,
                "usd": usd,
                "cr": billing.cache_read,
                "cw": billing.cache_write + billing.cache_write_1h,
                "b": billing.batch,
            },
        )


class DbSelectionMemory:
    """The select role's earlier decisions, per workspace (table selection_memory). The key carries the
    provider, the select model and the cache salt, so another model or an evaluation run starts fresh."""

    def __init__(self, db: Database, ws: uuid.UUID, settings: Settings, provider: str, salt: str | None = None) -> None:
        self.db, self.ws = db, ws
        salt = salt if salt is not None else settings.llm_cache_salt
        self.prefix = f"{provider}|{settings.model_for('select') or ''}|{salt}|"

    def get(self, key: str) -> dict[str, bool] | None:
        with self.db.tx(self.ws) as tx:
            row = tx.one(
                "select seen from selection_memory where workspace_id = %(ws)s and key = %(k)s",
                {"k": self.prefix + key},
            )
        return dict(row["seen"]) if row else None

    def put(self, key: str, seen: dict[str, bool]) -> None:
        with self.db.tx(self.ws) as tx:
            tx.execute(
                "insert into selection_memory (workspace_id, key, seen) values (%(ws)s, %(k)s, %(s)s) "
                "on conflict (workspace_id, key) do update set seen = excluded.seen, updated_at = now()",
                {"k": self.prefix + key, "s": jsonb(seen)},
            )


# --- analyse job ----------------------------------------------------------------------------------

DERIVED = ("action_proposal", "proposal", "contradiction", "topic_statement", "claim", "duplicate_group")


def scope_items(packs: dict[str, Pack], scope: dict[str, list[str]]) -> list[pl.ScopeItem]:
    out = []
    for pack_id, clauses in scope.items():
        pack = packs.get(pack_id)
        if pack is None:  # a workspace's own standard deleted after it was put in scope
            continue
        wanted = set(clauses)
        for req in pack.requirements:
            if req.clause in wanted:
                out.append(pl.ScopeItem(f"{pack_id}:{req.clause}", pack_id, pack.short_name, req))
    return out


# Budget estimate (design: token budget), per role. Calibrated on the real-size synthetic set on
# 2026-12-24 (docs/reference/pricing-cost-model.md): 60 documents, 27 requirements. Dutch document text
# with its passage markup runs at about 2.2 characters per token. Claims are taken at what the smaller
# model writes (about 1.6 times what it reads, up to 40 claims), the larger of the two profiles, so the
# estimate errs high.
EST_CHARS_PER_TOKEN = 2.2
EST_CLAIMS_PROMPT = 2_300  # per document: prompt, schema and wrapper
EST_CLAIMS_OUT_SHARE = 1.65  # claims written, as a share of the document read
EST_CLAIMS_OUT_MAX = 8_500  # at most 40 claims per document
EST_LANDSCAPE = 1.35  # summarize and compare read the claims and write about a third of that
EST_TRIAGE_CALL = 2_900  # per requirement: prompt, schema, wrapper and the answer
EST_SELECT_CALL = 3_400  # per part read by the select role: prompt, schema, wrapper and the answer
EST_SELECTED_LONGER = 1.4  # the passages selection keeps are longer than the average candidate
EST_PREPARE_CALL = 2_800
EST_BATCH_OUT = 2_000  # an answer, thinking included, while its batch runs (0.5 to 1.3 thousand on the demo set)


def estimate_tokens(
    primaries: Sequence[pl.DocInput], scope: Sequence[pl.ScopeItem], max_passages: int, select_keep: int = 0
) -> int:
    """Tokens one scan will use, before any call: claims read every document once, summarize and
    compare read the claims, triage sends the candidate passages of each requirement (the same
    selection the triage step makes; with selection, the select role reads them and triage reads the
    passages it keeps), preparation one call per requirement at most."""
    claims_out = 0.0
    doc_tokens = 0.0
    for d in primaries:
        t = sum(len(p.text) for p in d.passages) / EST_CHARS_PER_TOKEN
        doc_tokens += t
        claims_out += min(t * EST_CLAIMS_OUT_SHARE, EST_CLAIMS_OUT_MAX)
    claims = doc_tokens + EST_CLAIMS_PROMPT * len(primaries) + claims_out
    landscape = EST_LANDSCAPE * claims_out
    triage = 0.0
    for item in scope:
        picked = pl.candidates(item, primaries, max_passages)[0]
        sent = sum(len(p.text) for p in picked)
        if select_keep and len(picked) > select_keep:
            parts = max(1, -(-sent // pl.SELECT_CHUNK_CHARS))
            triage += sent / EST_CHARS_PER_TOKEN + parts * EST_SELECT_CALL
            sent = int(sent * select_keep / len(picked) * EST_SELECTED_LONGER)
        triage += sent / EST_CHARS_PER_TOKEN + EST_TRIAGE_CALL
    return int(claims + landscape + triage + EST_PREPARE_CALL * len(scope))


def selection_size(settings: Settings, provider_name: str) -> int:
    """Passages the select role keeps per requirement; 0 when no model is set for it (selection off). The
    fake provider always selects, so the end-to-end check covers the step."""
    if settings.model_for("select") or provider_name == "fake":
        return settings.triage_select_passages
    return 0


# Tests replace the recogniser here; otherwise it comes from the settings (MASKING_NER_URL).
DETECTOR_OVERRIDE: Detector | None = None


def run_analyse(
    db: Database,
    ws: uuid.UUID,
    scan_id: uuid.UUID,
    settings: Settings,
    provider: LlmProvider,
    packs: dict[str, Pack],
    job_kind: str = "analyse",
) -> str:
    """Returns the final state: succeeded, partial or failed; `ingested` for an ingest-only scan before
    its model step."""
    with db.tx(ws) as tx:
        scan = tx.one("select * from scan where workspace_id = %(ws)s and id = %(s)s", {"s": scan_id})
    assert scan is not None
    ingest_phase = scan["mode"] == "ingest" and job_kind == "analyse"
    if ingest_phase and scan["model_requested_at"] is not None:
        # An ingest job claimed again after its scan was ingested and got its model step (a lost lease):
        # the `model` job does that step; this one must not run it a second time.
        return str(scan["state"])
    with db.tx(ws) as tx:
        audit = get_audit(tx)
        for table in DERIVED:  # a retried job starts the analysis again; cached answers make that cheap
            tx.execute(f"delete from {table} where workspace_id = %(ws)s and scan_id = %(s)s", {"s": scan_id})  # noqa: S608
        # Exact copies are marked by dedup below; a retried job or a model step after ingest finds them
        # again from the same read documents.
        tx.execute(
            "update scan_document set status = 'read', skip_reason = null where workspace_id = %(ws)s "
            "and scan_id = %(s)s and skip_reason = 'duplicate_exact'",
            {"s": scan_id},
        )
        set_scan(tx, scan_id, state="running", step="dedup", prompt_versions=versions(), chapters=None)
        docs_rows = tx.all(
            "select sd.document_id, sd.version_id, sd.status, sd.skip_reason, d.name, d.media_type, d.modified, "
            "d.source_id, d.path, s.position, v.bytes_sha256 from scan_document sd "
            "join document d on d.workspace_id = sd.workspace_id and d.id = sd.document_id "
            "join source s on s.workspace_id = d.workspace_id and s.id = d.source_id "
            "left join document_version v on v.workspace_id = sd.workspace_id and v.id = sd.version_id "
            "where sd.workspace_id = %(ws)s and sd.scan_id = %(s)s order by s.position, d.path",
            {"s": scan_id},
        )
        read_ids = [r["version_id"] for r in docs_rows if r["status"] == "read"]
        passages = tx.all(
            "select version_id, ordinal, label, text, addresses_model from passage where workspace_id = %(ws)s "
            "and version_id = any(%(v)s) order by version_id, ordinal",
            {"v": read_ids},
        )
        choices = [
            r["target_key"]
            for r in tx.all(
                "select target_key from decision where workspace_id = %(ws)s and target_type = 'document' "
                "and field = 'primary' order by id"
            )
        ]
        sources_failed = tx.one(
            "select count(*) as n from scan_source where workspace_id = %(ws)s and scan_id = %(s)s "
            "and state = 'failed'",
            {"s": scan_id},
        )
    by_version: dict[Any, list[dict[str, Any]]] = {}
    for p in passages:
        by_version.setdefault(p["version_id"], []).append(p)
    names = {r["document_id"]: r["name"] for r in docs_rows}

    # 3. dedup
    texts = [
        DocText(
            id=r["document_id"],
            order=i,
            modified=r["modified"].isoformat() if r["modified"] else "",
            bytes_sha256=r["bytes_sha256"],
            passages=tuple((p["label"], p["text"]) for p in by_version.get(r["version_id"], [])),
        )
        for i, r in enumerate(docs_rows)
        if r["status"] == "read"
    ]
    groups = find_groups(texts, settings.near_duplicate_threshold, names)
    apply_primary_choices(groups, choices, texts, names)
    group_of = {m: g.id for g in groups for m in g.members}
    not_primary = {m for g in groups for m in g.members if m != g.primary}
    exact_copies = {m for g in groups if g.kind == "exact" for m in g.members if m != g.primary}
    with db.tx(ws) as tx:
        tx.many(
            "insert into duplicate_group (workspace_id, scan_id, id, kind, primary_document_id, document_ids, "
            "differences) values (%(ws)s, %(s)s, %(id)s, %(k)s, %(p)s, %(m)s, %(d)s)",
            [
                {
                    "s": scan_id,
                    "id": g.id,
                    "k": g.kind,
                    "p": g.primary,
                    "m": jsonb(g.members),
                    "d": jsonb(g.differences),
                }
                for g in groups
            ],
        )
        for r in docs_rows:
            did = r["document_id"]
            tx.execute(
                "update scan_document set duplicate_group = %(g)s, is_primary = %(p)s, "
                "status = case when %(copy)s then 'skipped' else status end, "
                "skip_reason = case when %(copy)s then 'duplicate_exact' else skip_reason end "
                "where workspace_id = %(ws)s and scan_id = %(s)s and document_id = %(d)s",
                {
                    "g": group_of.get(did),
                    "p": did not in not_primary,
                    "copy": did in exact_copies,
                    "s": scan_id,
                    "d": did,
                },
            )
        progress(tx, scan_id, "dedup", 1, 1)

    primaries = [
        pl.DocInput(
            id=r["document_id"],
            name=r["name"],
            media_type=r["media_type"],
            passages=tuple(
                pl.PassageRef(
                    r["document_id"], str(r["version_id"]), p["ordinal"], p["label"], p["text"], p["addresses_model"]
                )
                for p in by_version.get(r["version_id"], [])
            ),
        )
        for r in docs_rows
        if r["status"] == "read" and r["document_id"] not in not_primary
    ]
    searched = len(primaries)
    unreadable = sum(1 for r in docs_rows if r["status"] == "unreadable")
    scope = scope_items(packs, audit.scope)
    counters = pl.Counters()

    def step(name: str, done: int, total: int) -> None:
        with db.tx(ws) as tx:
            progress(tx, scan_id, name, done, total)

    # Ingest only (add-ingest-first): no model call. The scan ends `ingested` with what was read, the
    # duplicates, a masking preview and the model step's estimate; the model step is a `model` job later.
    if ingest_phase:
        return _finish_ingest(db, ws, scan_id, settings, provider, primaries, names, scope, step)

    # Masking (ADR 0014), when the owner switched it on or this scan's model step chose it: every input
    # masked before any model call, the guard in front of the provider. Masking that cannot run stops the
    # scan here; nothing is sent.
    masker: Masker | None = None
    masking_report: dict[str, Any] | None = None
    guard: GuardedProvider | None = None
    if masking_store.is_enabled(db, ws) or scan["masking_choice"] == "on":
        set_step(db, ws, scan_id, "mask")
        try:
            key = key_for(settings, ws)
            with db.tx(ws) as tx:
                found_entries = masking_store.entries(tx)
                dict_version = masking_store.version(tx)
            detector = DETECTOR_OVERRIDE or detector_from_settings(settings)
            step("mask", 0, sum(len(d.passages) for d in primaries))
            m = mask_inputs(
                db, ws, key, found_entries, detector, primaries, names, scope, lambda d, t: step("mask", d, t)
            )
        except (MaskingUnavailable, MaskingCollision) as exc:
            code = "masking_collision" if isinstance(exc, MaskingCollision) else "masking_unavailable"
            _store_masking(db, ws, scan_id, {"enabled": True, "stopped": code})
            _finish(db, ws, scan_id, "failed", f"{code}: {exc}; no text was sent to the model")
            return "failed"
        primaries, names, scope, masker = m.primaries, m.names, m.scope, m.masker
        masking_report = {**m.report, "dictionary_version": dict_version}
        guard = GuardedProvider(provider, masker)
        provider = guard
    call = DbCaller(db, ws, scan_id, provider, settings, int(scan["token_budget"]), masker, scan["cache_salt"])
    workers = getattr(provider, "workers", 0) or settings.llm_concurrency  # a batch provider sets its own

    keep = selection_size(settings, provider.name)
    memory = DbSelectionMemory(db, ws, settings, provider.name, scan["cache_salt"])
    estimate = estimate_tokens(primaries, scope, settings.triage_max_passages, keep)
    with db.tx(ws) as tx:
        set_scan(tx, scan_id, estimate_tokens=estimate)
    # A budget cut by what is left of the allowance does not refuse the scan up front: it runs until the
    # allowance is used, the rest ends not assessed, and a later scan reuses what was read.
    if estimate > call.budget and not scan["allowance_limited"]:
        _finish(db, ws, scan_id, "failed", f"over_budget: estimate {estimate} tokens, budget {call.budget}")
        return "failed"

    try:
        # 4. claims
        step("claims", 0, len(primaries))
        claims = pl.extract_claims(call, primaries, counters, workers, names)
        step("claims", len(primaries), len(primaries))
        # 5. landscape
        statements = pl.build_landscape(call, claims, names, counters, workers)
        step("landscape", 1, 1)
        # 6. contradictions
        found = pl.find_contradictions(call, claims, names, group_of, scope, counters, workers)
        step("contradictions", 1, 1)
    except pl.BudgetExhausted as exc:
        _store_masking(db, ws, scan_id, _masking_summary(masking_report, masker, counters, guard))
        code = "monthly_budget" if isinstance(exc, MonthlyBudgetExhausted) else "budget_exhausted"
        _finish(db, ws, scan_id, "partial", f"{code}: {exc}")
        return "partial"
    with db.tx(ws) as tx:
        tx.many(
            "insert into claim (workspace_id, scan_id, id, document_id, version_id, ordinal, topic, statement, "
            "quote_start, quote_end) values (%(ws)s, %(s)s, %(id)s, %(d)s, %(v)s, %(o)s, %(t)s, %(st)s, %(a)s, %(b)s)",
            [
                {
                    "s": scan_id,
                    "id": c.id,
                    "d": c.document_id,
                    "v": c.quote.version_id,
                    "o": c.quote.ordinal,
                    "t": c.topic,
                    "st": c.statement,
                    "a": c.quote.start,
                    "b": c.quote.end,
                }
                for c in claims
            ],
        )
        order: dict[str, int] = {}
        rows = []
        for st in statements:
            order[st.topic] = order.get(st.topic, 0) + 1
            rows.append(
                {"s": scan_id, "t": st.topic, "o": order[st.topic], "x": st.text, "c": jsonb(list(st.claim_ids))}
            )
        tx.many(
            "insert into topic_statement (workspace_id, scan_id, topic, ordinal, text, claim_ids) "
            "values (%(ws)s, %(s)s, %(t)s, %(o)s, %(x)s, %(c)s)",
            rows,
        )
        tx.many(
            "insert into contradiction (workspace_id, scan_id, id, topic, claim_a, claim_b, explanation, "
            "requirement_keys) values (%(ws)s, %(s)s, %(id)s, %(t)s, %(a)s, %(b)s, %(e)s, %(r)s)",
            [
                {
                    "s": scan_id,
                    "id": c.id,
                    "t": c.topic,
                    "a": c.claim_a,
                    "b": c.claim_b,
                    "e": c.explanation,
                    "r": jsonb(list(c.requirement_keys)),
                }
                for c in found
            ],
        )

    # 7. triage
    index = (
        Bm25Index.build(primaries)
        if settings.triage_prefilter == "bm25"
        and sum(len(d.passages) for d in primaries) > settings.triage_max_passages
        else None
    )
    exhausted = threading.Event()
    done_n = [0]
    count_lock = threading.Lock()

    def assess(item: pl.ScopeItem) -> pl.Proposal:
        if not exhausted.is_set():
            try:
                return pl.triage_requirement(
                    call,
                    item,
                    primaries,
                    names,
                    searched,
                    unreadable,
                    settings.triage_max_passages,
                    counters,
                    keep,
                    memory,
                    index,
                )
            except pl.BudgetExhausted:
                exhausted.set()
        return pl.Proposal(item.key, State.NOT_ASSESSED, "budget_exhausted", Basis.ABSENCE, pl.BUDGET_TEXT, (), 0, 0)

    # Chapter by chapter: the requirements are taken in chapter order, and a chapter's proposals are stored
    # together as soon as its last one is there, so a running scan can show it. Requirements of the next
    # chapter may already be in flight, so this costs no time.
    plan = pl.chapters(scope)
    chapter_of = {item.key: n for n, c in enumerate(plan) for item in c.items}
    waiting = [len(c.items) for c in plan]
    ready: list[dict[str, pl.Proposal]] = [{} for _ in plan]

    def triage(item: pl.ScopeItem) -> pl.Proposal:
        prop = assess(item)
        n = chapter_of[item.key]
        with count_lock:
            ready[n][item.key] = prop
            waiting[n] -= 1
            if waiting[n] == 0:
                with db.tx(ws) as tx:
                    _store_proposals(tx, scan_id, [ready[n][i.key] for i in plan[n].items])
            if prop.reason_code != "budget_exhausted":
                done_n[0] += 1
                step("triage", done_n[0], len(scope))
        return prop

    with db.tx(ws) as tx:
        set_scan(
            tx,
            scan_id,
            chapters=[
                {"pack": c.pack_id, "standard": c.standard_short, "chapter": c.name, "keys": [i.key for i in c.items]}
                for c in plan
            ],
        )
        progress(tx, scan_id, "triage", 0, len(scope))
    assessed = pl.run_parallel([i for c in plan for i in c.items], triage, workers)
    by_key = {p.key: p for p in assessed}
    proposals = [by_key[i.key] for i in scope]
    step("triage", len(scope), len(scope))

    # 8. prepare: one call per requirement that needs an action and was assessed
    items = {s.key: s for s in scope}
    open_props = [p for p in proposals if p.state in (State.MINOR, State.MAJOR, State.UNCLEAR_INTERVIEW)]

    def prepare(p: pl.Proposal) -> pl.ActionProposal | None:
        if exhausted.is_set():
            return None
        try:
            return pl.prepare_requirement(call, items[p.key], p, names, counters)
        except pl.BudgetExhausted:
            exhausted.set()
            return None

    step("prepare", 0, len(open_props))
    actions = [a for a in pl.run_parallel(open_props, prepare, workers) if a is not None]
    step("prepare", len(open_props), len(open_props))
    with db.tx(ws) as tx:
        tx.many(
            "insert into action_proposal (workspace_id, scan_id, requirement_key, text, questions) "
            "values (%(ws)s, %(s)s, %(k)s, %(t)s, %(q)s)",
            [
                {"s": scan_id, "k": a.key, "t": a.text, "q": jsonb([{"role": r, "text": t} for r, t in a.questions])}
                for a in actions
            ],
        )
    failed_triage = sum(1 for p in proposals if p.reason_code in ("failed", "budget_exhausted", "masking_refused"))
    reasons = []
    if exhausted.is_set():
        reasons.append("monthly_budget" if call.monthly_stopped else "budget_exhausted")
    if counters.masking_refused:
        reasons.append(f"{counters.masking_refused} requests refused by the masking guard (masking_refused)")
    if counters.failed_calls:
        reasons.append(f"{counters.failed_calls} model calls failed")
    if sources_failed and sources_failed["n"]:
        reasons.append(f"{sources_failed['n']} sources failed")
    state = "partial" if reasons or failed_triage else "succeeded"
    note = "; ".join(reasons) or None
    if counters.dropped_quotes or counters.dropped_ids:
        note = (note + "; " if note else "") + (
            f"{counters.dropped_quotes} quotes and {counters.dropped_ids} ids from the model were dropped by the checks"
        )
    _store_masking(db, ws, scan_id, _masking_summary(masking_report, masker, counters, guard))
    _finish(db, ws, scan_id, state, note)
    return state


def _store_proposals(tx: Tx, scan_id: uuid.UUID, proposals: Sequence[pl.Proposal]) -> None:
    tx.many(
        "insert into proposal (workspace_id, scan_id, requirement_key, state, reason_code, basis, rationale, "
        "model_answer, quotes, candidates, sent, dropped_quotes, trace) values (%(ws)s, %(s)s, %(k)s, %(st)s, "
        "%(rc)s, %(b)s, %(r)s, %(m)s, %(q)s, %(c)s, %(n)s, %(d)s, %(tr)s)",
        [
            {
                "s": scan_id,
                "k": p.key,
                "st": str(p.state),
                "rc": p.reason_code,
                "b": str(p.basis),
                "r": p.rationale,
                "m": jsonb(p.model_answer) if p.model_answer is not None else None,
                "q": jsonb(
                    [
                        {
                            "document_id": q.document_id,
                            "version_id": q.version_id,
                            "ordinal": q.ordinal,
                            "start": q.start,
                            "end": q.end,
                        }
                        for q in p.quotes
                    ]
                ),
                "c": p.candidates,
                "n": p.sent,
                "d": p.dropped_quotes,
                "tr": jsonb(p.trace) if p.trace is not None else None,
            }
            for p in proposals
        ],
    )


def _finish_ingest(
    db: Database,
    ws: uuid.UUID,
    scan_id: uuid.UUID,
    settings: Settings,
    provider: LlmProvider,
    primaries: list[pl.DocInput],
    names: dict[str, str],
    scope: list[pl.ScopeItem],
    step: Any,
) -> str:
    """Close an ingest-only scan: a masking preview with our own recogniser when the instance can mask
    (counts only; its detections are cached, so the model step does not run the recogniser again), and
    the token estimate of the model step. Nothing is sent to a model."""
    report: dict[str, Any] | None = None
    if available(settings):
        set_step(db, ws, scan_id, "mask")
        try:
            key = key_for(settings, ws)
            with db.tx(ws) as tx:
                found_entries = masking_store.entries(tx)
                dict_version = masking_store.version(tx)
            detector = DETECTOR_OVERRIDE or detector_from_settings(settings)
            step("mask", 0, sum(len(d.passages) for d in primaries))
            m = mask_inputs(
                db, ws, key, found_entries, detector, primaries, names, scope, lambda d, t: step("mask", d, t)
            )
            report = {**m.report, "dictionary_version": dict_version, **m.masker.report()}
        except (MaskingUnavailable, MaskingCollision) as exc:
            report = {"stopped": "masking_collision" if isinstance(exc, MaskingCollision) else "masking_unavailable"}
        report = {**report, "enabled": False, "preview": True}
    keep = selection_size(settings, provider.name)
    estimate = estimate_tokens(primaries, scope, settings.triage_max_passages, keep)
    with db.tx(ws) as tx:
        set_scan(tx, scan_id, estimate_tokens=estimate)
    _store_masking(db, ws, scan_id, report)
    _finish(db, ws, scan_id, "ingested", None)
    return "ingested"


def _masking_summary(
    base: dict[str, Any] | None, masker: Masker | None, counters: pl.Counters, guard: GuardedProvider | None
) -> dict[str, Any] | None:
    """The scan's masking report: counts, versions and entry ids; never a value."""
    if base is None or masker is None:
        return None
    return {
        **base,
        **masker.report(),
        "refused_requests": guard.refused if guard is not None else 0,
        "items_refused": counters.masking_refused,
        "quotes_cut_by_placeholder": counters.cut_quotes,
    }


def _store_masking(db: Database, ws: uuid.UUID, scan_id: uuid.UUID, report: dict[str, Any] | None) -> None:
    if report is None:
        return
    with db.tx(ws) as tx:
        tx.execute(
            "update scan set masking = %(m)s where workspace_id = %(ws)s and id = %(s)s",
            {"m": jsonb(report), "s": scan_id},
        )


def set_step(db: Database, ws: uuid.UUID, scan_id: uuid.UUID, name: str) -> None:
    with db.tx(ws) as tx:
        set_scan(tx, scan_id, step=name)


def _finish(db: Database, ws: uuid.UUID, scan_id: uuid.UUID, state: str, reason: str | None) -> None:
    with db.tx(ws) as tx:
        tx.execute(
            "update scan set state = %(st)s, reason = %(r)s, step = 'done', finished_at = now(), "
            "cost_usd = (select coalesce(sum(cost_usd), 0) from llm_call where workspace_id = %(ws)s "
            "and scan_id = %(s)s) where workspace_id = %(ws)s and id = %(s)s",
            {"st": state, "r": reason, "s": scan_id},
        )


def fail_scan(db: Database, ws: uuid.UUID, scan_id: uuid.UUID, reason: str) -> None:
    _finish(db, ws, scan_id, "failed", reason)


def sources_by_id(sources: Sequence[ConfiguredSource]) -> dict[str, ConfiguredSource]:
    return {s.id: s for s in sources}
