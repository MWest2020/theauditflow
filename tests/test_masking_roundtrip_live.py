"""Masking round trip against the real Anthropic API (evaluation of 29 December 2026; synthetic data only).

Skipped unless LIVE_MASKING_ROUNDTRIP=1 (the scan) or LIVE_MASKING_PROBE=1 (the stress probe alone),
ANTHROPIC_API_KEY and MASKING_NER_URL (our own recogniser instance) are set; CI never runs it. It scans
the Noordwal demo set with planted synthetic identifiers, masking on, through the `anthropic` provider,
and keeps every outgoing request and every answer in memory only. Then: what left the host, how the
placeholders came back, and whether the overview and the export show the original values. Counts go to
ROUNDTRIP_OUT (JSON) when set; no value is printed or written.

    LIVE_MASKING_ROUNDTRIP=1 ANTHROPIC_API_KEY=... MASKING_NER_URL=http://127.0.0.1:18080 \
      ROUNDTRIP_OUT=/tmp/roundtrip.json uv run pytest -q tests/test_masking_roundtrip_live.py
"""

from __future__ import annotations

import io
import json
import os
import re
import secrets
import uuid
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import PASSWORD, WsClient
from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import REPO_ROOT, Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.evaluation_roundtrip import (
    PROBE_SCHEMA,
    PROBE_TASKS,
    answer_forms,
    issued_codes,
    payload_leaks,
    plant_demo,
    residue,
    strings_of,
    unflagged_shapes,
)
from theauditflow.llm.port import LlmError, LlmProvider, LlmRequest, LlmResponse, Role
from theauditflow.llm.select import provider_from_settings
from theauditflow.masking import store as ms
from theauditflow.masking.guard import GuardedProvider
from theauditflow.masking.placeholders import PLACEHOLDER
from theauditflow.packs.loader import load_packs
from theauditflow.store import DEMO_WORKSPACE, seed, start_scan
from theauditflow.worker import queue
from theauditflow.worker import scan as scan_mod
from theauditflow.worker.main import drain

LIVE = os.environ.get("LIVE_MASKING_ROUNDTRIP") == "1"
live_scan = pytest.mark.skipif(
    not (LIVE and os.environ.get("ANTHROPIC_API_KEY") and os.environ.get("MASKING_NER_URL")),
    reason="live round trip: set LIVE_MASKING_ROUNDTRIP=1, ANTHROPIC_API_KEY and MASKING_NER_URL",
)
TEXT_DIR = REPO_ROOT / "eval" / "demo" / "documents" / "text"
ID_FIELDS = {"passage_id", "claim_a", "claim_b", "claim_ids", "passage_ids", "requirement_keys", "topic",
             "also_topic", "state", "basis", "role"}  # fmt: skip


class Recording:
    """Every request that passed the guard (what left the host) and its answer, in memory only."""

    def __init__(self, inner: LlmProvider) -> None:
        self.inner, self.name = inner, inner.name
        self.pairs: list[tuple[LlmRequest, LlmResponse]] = []
        self.tokens = Counter[str]()
        self.failures = Counter[str]()  # role, failure kind and the schema path, never a value

    def complete(self, req: LlmRequest) -> LlmResponse:
        try:
            res = self.inner.complete(req)
        except LlmError as exc:
            detail = re.sub(r"\[\d+\]", "[i]", exc.detail.split(";")[0])[:80] if exc.failure == "schema" else ""
            self.failures[f"{req.role}:{exc.failure}:{detail}"] += 1
            raise
        self.pairs.append((req, res))
        self.tokens[f"{res.model_id}:in"] += res.input_tokens
        self.tokens[f"{res.model_id}:out"] += res.output_tokens
        return res


def _texts(parsed: dict[str, Any], skip: set[str]) -> list[tuple[str, str]]:
    """(field, text) of every free-text string in an answer."""
    out: list[tuple[str, str]] = []

    def walk(o: Any, key: str) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, str) and key not in skip:
            out.append((key, o))

    walk(parsed, "")
    return out


def _norm(s: str) -> str:
    return " ".join(s.split()).casefold()


@live_scan
def test_live_masked_scan_round_trip(
    db: Database, make_settings: Callable[..., Settings], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    planted = tmp_path / "planted"
    gold = plant_demo(TEXT_DIR, planted)
    settings = make_settings(
        data_mode="scan",
        folder_source_enabled=True,
        folder_source_path=str(planted),
        masking_secret=secrets.token_urlsafe(32),
        masking_ner_url=os.environ["MASKING_NER_URL"],
        llm_provider="anthropic",
        anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
        llm_model_profile=os.environ.get("ROUNDTRIP_PROFILE", "quality"),
        llm_concurrency=4,
        llm_cache_salt=f"roundtrip-{uuid.uuid4()}",
    )
    seen: dict[str, Any] = {}
    real = scan_mod.mask_inputs

    def capture(*a: Any, **kw: Any) -> Any:
        seen["masked"] = real(*a, **kw)
        return seen["masked"]

    monkeypatch.setattr(scan_mod, "mask_inputs", capture)
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    ms.set_enabled(db, DEMO_WORKSPACE, True)
    with db.tx(DEMO_WORKSPACE) as tx:  # the organisation's own name, as an owner would enter it
        ms.add_entry(tx, "dictionary", "Noordwal", "ORG", False, False, True, "test")
    rec = Recording(provider_from_settings(settings))
    scan_id = start_scan(db, DEMO_WORKSPACE, settings, audit, sources, "test", "anthropic")
    drain(db, settings, rec, load_packs(settings.normpack_dir), sources)
    state = queue.wait_idle(db, DEMO_WORKSPACE, scan_id, 30)
    with db.tx(DEMO_WORKSPACE) as tx:
        row = tx.one("select reason, masking from scan where id = %(s)s", {"s": scan_id})
    assert row is not None
    assert state in ("succeeded", "partial"), row["reason"]
    masker = seen["masked"].masker
    report = row["masking"]

    # 1. What left the host: system prompt and user content of every request that passed the guard.
    payloads = [r.system + "\n" + r.user_content for r, _ in rec.pairs]
    leaks = payload_leaks(gold, payloads)
    org_leaks = sum(1 for p in payloads if re.search("noordwal", p, re.IGNORECASE))

    # 2. How the placeholders came back, per role.
    forms: dict[str, Counter[str]] = {}
    quotes_back = 0
    for req, res in rec.pairs:
        c = forms.setdefault(str(req.role), Counter())
        for field, text in _texts(res.parsed, ID_FIELDS):
            c.update(answer_forms(text, req.user_content, masker))
            if field == "quote_text" and PLACEHOLDER.search(text):
                quotes_back += 1

    # 3. What the overview and the export show.
    auth.throttle.reset()
    client = WsClient(create_app(settings), base_url="https://testserver")
    assert client.post("/v1/session", json={"password": PASSWORD}).status_code == 200
    overview = client.get("/v1/overview").json()
    xlsx = client.get(f"/v1/audits/{overview['audit_id']}/export.xlsx")
    assert xlsx.status_code == 200
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(xlsx.content), read_only=True)
    cells = [str(v) for ws in wb.worksheets for r in ws.iter_rows(values_only=True) for v in r if v is not None]
    shown = [*strings_of(overview), *cells]
    shown_norm = "\n".join(_norm(t) for t in shown)
    codes = set().union(*(issued_codes(r.user_content) for r, _ in rec.pairs))
    left = residue(shown, codes)

    # quotes: original characters, found literally in the planted documents; those that carry a planted value
    docs_norm = "\n".join(_norm(p.read_text(encoding="utf-8")) for p in planted.iterdir())
    quotes: list[str] = []

    def collect(o: Any) -> None:
        if isinstance(o, dict):
            if {"document_id", "anchor", "text"} <= o.keys():
                quotes.append(o["text"])
            for v in o.values():
                collect(v)
        elif isinstance(o, list):
            for v in o:
                collect(v)

    collect(overview)
    values = {g.value for g in gold}
    quotes_literal = sum(1 for q in quotes if _norm(q) in docs_norm)
    quotes_with_value = sum(1 for q in quotes if any(_norm(v) in _norm(q) for v in values))

    # model text as stored: statements, summaries, contradictions, rationales, actions, interview questions
    with db.tx(DEMO_WORKSPACE) as tx:
        q = {"s": scan_id}
        stored = [r["t"] for r in tx.all("select statement as t from claim where scan_id = %(s)s", q)]
        stored += [r["t"] for r in tx.all("select text as t from topic_statement where scan_id = %(s)s", q)]
        stored += [r["t"] for r in tx.all("select explanation as t from contradiction where scan_id = %(s)s", q)]
        stored += [r["t"] for r in tx.all("select rationale as t from proposal where scan_id = %(s)s", q)]
        for r in tx.all("select text, questions from action_proposal where scan_id = %(s)s", q):
            stored += [r["text"], *(x["text"] for x in r["questions"])]
        calls = tx.all(
            "select role, outcome, count(*) as n from llm_call where scan_id = %(s)s group by role, outcome", q
        )
        not_assessed = tx.all(
            "select reason_code, count(*) as n from proposal where scan_id = %(s)s and state = 'not_assessed' "
            "group by reason_code",
            q,
        )
    stored_norm = "\n".join(_norm(t) for t in stored)
    left_stored = residue(stored, codes)

    # model text with a placeholder: restored from that request, then found verbatim where it is kept and shown
    restored = Counter[str]()
    used: set[str] = set()
    for req, res in rec.pairs:
        for _field, text in _texts(res.parsed, ID_FIELDS | {"quote_text"}):
            hits = [m.group(0) for m in PLACEHOLDER.finditer(text) if m.group(0) in req.user_content]
            if not hits:
                continue
            used.update(hits)
            out, _unknown = masker.restore(text, req.user_content)
            role = str(req.role)
            restored[f"{role}:with_placeholder"] += 1
            restored[f"{role}:stored_verbatim"] += _norm(out) in stored_norm
            restored[f"{role}:shown_verbatim"] += _norm(out) in shown_norm
            restored[f"{role}:with_planted_value"] += any(_norm(v) in _norm(out) for v in values)
    # every value a placeholder in model text restores to is the documents' own spelling
    docs_ws = "\n".join(" ".join(p.read_text(encoding="utf-8").split()) for p in planted.iterdir())
    surfaces_literal = sum(1 for ph in used if " ".join(masker.surface[ph].split()) in docs_ws)
    # spellings: a value written in more than one way restores to its first spelling in model text
    spellings: dict[str, set[str]] = {}
    for g in gold:
        spellings.setdefault(_norm(g.value), set()).add(" ".join(g.value.split()))
    multi = sum(1 for s in spellings.values() if len(s) > 1)

    # 4. Stress probe: free-text tasks that invite a model to change placeholders.
    blocks = []
    for req, _ in rec.pairs:
        if req.role is Role.CLAIMS:
            for m in re.finditer(r"<passage id=\"[^\"]+\"[^>]*>\n(.*?)\n</passage>", req.user_content, re.S):
                if "[PERSON-" in m.group(1) and m.group(1) not in blocks:
                    blocks.append(m.group(1))
    blocks = blocks[: int(os.environ.get("ROUNDTRIP_PROBE_PASSAGES", "20"))]
    probe_role = Role(os.environ.get("ROUNDTRIP_PROBE_ROLE", "triage"))
    probe_model = settings.model_for(str(probe_role))
    probe = GuardedProvider(provider_from_settings(settings), masker)
    probe_forms: dict[str, Counter[str]] = {}
    probe_tokens = Counter[str]()
    probe_shapes: dict[str, Counter[str]] = {}
    for task, system in PROBE_TASKS.items():
        c = probe_forms.setdefault(task, Counter())
        for b in blocks:
            content = f"<document>\n{b}\n</document>"
            res = probe.complete(
                LlmRequest(probe_role, system, content, PROBE_SCHEMA, max_output_tokens=1500, prompt_version="probe")
            )
            probe_tokens["in"] += res.input_tokens
            probe_tokens["out"] += res.output_tokens
            c["placeholders_sent"] += len(PLACEHOLDER.findall(b))
            c.update(answer_forms(res.parsed["text"], content, masker))
            out, _unknown = masker.restore(res.parsed["text"], content)
            probe_shapes.setdefault(task, Counter()).update(unflagged_shapes(out, issued_codes(content)))

    result = {
        "state": state,
        "profile": settings.llm_model_profile,
        "requests": len(rec.pairs),
        "requests_by_role": dict(Counter(str(r.role) for r, _ in rec.pairs)),
        "payload_chars": sum(len(p) for p in payloads),
        "planted": {k: v["values"] for k, v in leaks.items()},
        "planted_occurrences": dict(Counter(g.kind for g in gold)),
        "payload_leaks": leaks,
        "requests_with_org_name": org_leaks,
        "masking_report": {k: v for k, v in report.items() if k not in ("entries", "by_document", "by_entry")},
        "answer_forms_by_role": {k: dict(v) for k, v in forms.items()},
        "quotes_sent_back_with_placeholder": quotes_back,
        "quotes_shown": len(quotes),
        "quotes_literal_in_documents": quotes_literal,
        "quotes_shown_with_planted_value": quotes_with_value,
        "model_text_restored": dict(restored),
        "residue_on_screen_and_export": left,
        "residue_in_stored_model_text": left_stored,
        "stored_model_texts": len(stored),
        "placeholders_used_in_model_text": len(used),
        "their_values_literal_in_documents": surfaces_literal,
        "values_with_more_than_one_spelling": multi,
        "probe_model": probe_model,
        "probe_passages": len(blocks),
        "probe_forms": {k: dict(v) for k, v in probe_forms.items()},
        "probe_refused": probe.refused,
        "probe_unflagged_shapes": {k: dict(v) for k, v in probe_shapes.items()},
        "llm_calls": {f"{r['role']}:{r['outcome']}": r["n"] for r in calls},
        "failures": dict(rec.failures),
        "not_assessed": {str(r["reason_code"]): r["n"] for r in not_assessed},
        "scan_reason": row["reason"],
        "tokens": dict(rec.tokens),
        "probe_tokens": dict(probe_tokens),
    }
    if os.environ.get("ROUNDTRIP_OUT"):
        Path(os.environ["ROUNDTRIP_OUT"]).write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")

    # What must hold: no pattern value or dictionary term left the host (the guard re-checks those), nothing on
    # the screen or in the export carries a placeholder or a code, and every quote shown is the documents' own text.
    for kind in ("EMAIL", "PHONE", "IBAN"):
        assert leaks[kind]["whole"] == 0, kind
    assert org_leaks == 0
    assert left["placeholders"] == 0 and left["codes"] == 0
    assert left_stored["placeholders"] == 0 and left_stored["codes"] == 0
    assert surfaces_literal == len(used)
    assert quotes and quotes_literal == len(quotes)


PROBE_ONLY = os.environ.get("LIVE_MASKING_PROBE") == "1"


@pytest.mark.skipif(
    not (PROBE_ONLY and os.environ.get("ANTHROPIC_API_KEY") and os.environ.get("MASKING_NER_URL")),
    reason="live probe: set LIVE_MASKING_PROBE=1, ANTHROPIC_API_KEY and MASKING_NER_URL",
)
def test_live_probe_on_masked_passages(tmp_path: Path) -> None:
    """The stress probe alone, without a scan (second probe of 29 December): the planted demo set's
    passages, masked as a scan masks them; the first ROUNDTRIP_PROBE_PASSAGES that carry a person
    placeholder, sent with each probe task. Each answer counts under both rules: exact placeholders only
    (the earlier rule, `intact`) and with the request's own unbracketed ones (`unbracketed`), so both
    restoration rates come from the same answers."""
    from theauditflow.extract import extract
    from theauditflow.masking.detector import OpenAnonymiserDetector
    from theauditflow.masking.dictionary import DictEntry, Dictionary
    from theauditflow.masking.mask import Masker

    planted = tmp_path / "planted"
    plant_demo(TEXT_DIR, planted)
    detector = OpenAnonymiserDetector(os.environ["MASKING_NER_URL"])
    masker = Masker(secrets.token_bytes(32), Dictionary([DictEntry(1, "Noordwal", "ORG")]), [], detector.version)
    blocks: list[str] = []
    for path in sorted(planted.iterdir()):
        for p in extract(path.name, "text/markdown", path.read_bytes()).passages:
            masked = masker.mask(p.text, detector.detect(p.text)).masked
            if "[PERSON-" in masked and masked not in blocks:
                blocks.append(masked)
    blocks = blocks[: int(os.environ.get("ROUNDTRIP_PROBE_PASSAGES", "20"))]
    settings = Settings(
        demo_password=PASSWORD,
        session_secret="s" * 40,
        llm_provider="anthropic",
        anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
        llm_model_profile=os.environ.get("ROUNDTRIP_PROFILE", "economy"),
    )
    probe_role = Role(os.environ.get("ROUNDTRIP_PROBE_ROLE", "claims"))
    probe = GuardedProvider(provider_from_settings(settings), masker)
    forms: dict[str, Counter[str]] = {}
    shapes: dict[str, Counter[str]] = {}
    tokens = Counter[str]()
    for task, system in PROBE_TASKS.items():
        c = forms.setdefault(task, Counter())
        for b in blocks:
            content = f"<document>\n{b}\n</document>"
            res = probe.complete(
                LlmRequest(probe_role, system, content, PROBE_SCHEMA, max_output_tokens=1500, prompt_version="probe")
            )
            tokens["in"] += res.input_tokens
            tokens["out"] += res.output_tokens
            c["placeholders_sent"] += len(PLACEHOLDER.findall(b))
            c.update(answer_forms(res.parsed["text"], content, masker))
            out, _unknown = masker.restore(res.parsed["text"], content)
            shapes.setdefault(task, Counter()).update(unflagged_shapes(out, issued_codes(content)))
    total = sum(forms.values(), Counter[str]())
    uses = total["intact"] + total["unbracketed"] + total["unflagged"]
    result = {
        "probe_model": settings.model_for(str(probe_role)),
        "probe_passages": len(blocks),
        "probe_forms": {k: dict(v) for k, v in forms.items()},
        "probe_total": dict(total),
        "restored_before": total["intact"],
        "restored_after": total["intact"] + total["unbracketed"],
        "uses": uses,
        "probe_unflagged_shapes": {k: dict(v) for k, v in shapes.items()},
        "probe_refused": probe.refused,
        "probe_tokens": dict(tokens),
    }
    if os.environ.get("ROUNDTRIP_OUT"):
        Path(os.environ["ROUNDTRIP_OUT"]).write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    assert blocks and probe.refused == 0
