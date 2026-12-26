"""Masking in a whole scan of the synthetic set (ADR 0014): with the owner's setting on, no captured request
of any role carries a dictionary term or a pattern value; quotes still verify and are stored as the original
text; masking that cannot run stops the scan before any call; the report holds no values; the API keeps the
lists and the setting to their roles."""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, WsClient
from tests.test_scan import FILES
from theauditflow.analysis.quotes import normalise
from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.llm.port import LlmProvider, LlmRequest, LlmResponse
from theauditflow.llm.select import provider_from_settings
from theauditflow.masking import store as ms
from theauditflow.masking.detector import DownDetector, StaticDetector
from theauditflow.masking.placeholders import PLACEHOLDER
from theauditflow.packs.loader import load_packs
from theauditflow.store import DEMO_WORKSPACE, seed, start_scan
from theauditflow.worker import queue
from theauditflow.worker import scan as scan_mod
from theauditflow.worker.main import drain

SECRET = "m" * 40
# Values in the demo documents the deterministic layers must remove from every request.
DICTIONARY = ["Noordwal"]
EMAIL = "incident@noordwal.invalid"


class Recording:
    def __init__(self, inner: LlmProvider) -> None:
        self.inner, self.name = inner, inner.name
        self.requests: list[LlmRequest] = []

    def complete(self, req: LlmRequest) -> LlmResponse:
        self.requests.append(req)
        return self.inner.complete(req)


@pytest.fixture
def mask_settings(make_settings: Callable[..., Settings], db: Database) -> Settings:
    return make_settings(
        data_mode="scan",
        database_url=db.url,
        folder_source_enabled=True,
        folder_source_path=f"{FILES / 'nextcloud'},{FILES / 'drive'}",
        masking_secret=SECRET,
        masking_ner_url="http://openanonymiser.lantri.svc:8080",
    )


def scan(db: Database, settings: Settings, provider: Recording, ws: uuid.UUID = DEMO_WORKSPACE) -> tuple[str, str]:
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    scan_id = start_scan(db, ws, settings, audit, sources, "test", "fake")
    drain(db, settings, provider, load_packs(settings.normpack_dir), sources)
    return queue.wait_idle(db, ws, scan_id, 5), str(scan_id)


def switch_on(db: Database, terms: list[str], settings: Settings | None = None) -> None:
    if settings is not None:
        seed(db, settings, configured_sources(settings))
    ms.set_enabled(db, DEMO_WORKSPACE, True)
    with db.tx(DEMO_WORKSPACE) as tx:
        for t in terms:
            ms.add_entry(tx, "dictionary", t, "ORG", False, False, True, "test")


def states(db: Database, scan_id: str) -> dict[str, tuple[str, str | None, int]]:
    with db.tx(DEMO_WORKSPACE) as tx:
        rows = tx.all(
            "select requirement_key, state, reason_code, quotes from proposal where workspace_id = %(ws)s "
            "and scan_id = %(s)s",
            {"s": uuid.UUID(scan_id)},
        )
    return {r["requirement_key"]: (r["state"], r["reason_code"], len(r["quotes"])) for r in rows}


@pytest.fixture
def detector(monkeypatch: pytest.MonkeyPatch) -> StaticDetector:
    d = StaticDetector({"Kwaliteitsmanager": "PERSON"})  # stands in for the recogniser in CI
    monkeypatch.setattr(scan_mod, "DETECTOR_OVERRIDE", d)
    return d


def test_masked_scan_sends_no_value_and_keeps_the_audit(db: Database, mask_settings: Settings, detector: Any) -> None:
    plain = Recording(provider_from_settings(mask_settings))
    state, plain_id = scan(db, mask_settings, plain)
    assert state == "succeeded"
    assert any("Noordwal" in r.user_content for r in plain.requests)  # the harness sees the values
    baseline = states(db, plain_id)

    switch_on(db, DICTIONARY)
    masked = Recording(provider_from_settings(mask_settings.model_copy(update={"llm_cache_salt": "masked"})))
    state, sid = scan(db, mask_settings.model_copy(update={"llm_cache_salt": "masked"}), masked)
    with db.tx(DEMO_WORKSPACE) as tx:
        why = tx.one("select reason, masking from scan where id = %(s)s", {"s": uuid.UUID(sid)})
    assert state == "succeeded", why
    roles = {str(r.role) for r in masked.requests}
    assert {"claims", "summarize", "compare", "triage", "prepare"} <= roles
    for r in masked.requests:
        content = r.user_content
        assert not re.search("noordwal", content, re.IGNORECASE), (r.role, content[:200])
        assert EMAIL not in content
    assert any(PLACEHOLDER.search(r.user_content) for r in masked.requests)
    # the audit comes out the same, contradictions keep their requirement links, quotes are original slices
    assert states(db, sid) == baseline

    def links(scan: str) -> list[Any]:
        with db.tx(DEMO_WORKSPACE) as tx:
            rows = tx.all("select id, requirement_keys from contradiction where scan_id = %(s)s order by id",
                          {"s": uuid.UUID(scan)})  # fmt: skip
        return [(r["id"], r["requirement_keys"]) for r in rows]

    assert links(sid) == links(plain_id) and any(k for _, k in links(sid))
    with db.tx(DEMO_WORKSPACE) as tx:
        rows = tx.all(
            "select c.quote_start, c.quote_end, p.text from claim c join passage p on p.workspace_id = "
            "c.workspace_id and p.version_id = c.version_id and p.ordinal = c.ordinal where c.scan_id = %(s)s",
            {"s": uuid.UUID(sid)},
        )
        report = tx.one("select masking from scan where id = %(s)s", {"s": uuid.UUID(sid)})
        quoted = tx.all(
            "select q->>'start' as a, q->>'end' as b, p.text from proposal r, jsonb_array_elements(r.quotes) q, "
            "passage p where r.scan_id = %(s)s and p.workspace_id = r.workspace_id "
            "and p.version_id = (q->>'version_id')::uuid and p.ordinal = (q->>'ordinal')::int",
            {"s": uuid.UUID(sid)},
        )
    assert rows and all(not PLACEHOLDER.search(r["text"][r["quote_start"] : r["quote_end"]]) for r in rows)
    slices = [r["text"][int(r["a"]) : int(r["b"])] for r in quoted]
    assert slices and not any(PLACEHOLDER.search(q) for q in slices)
    # a quote the model gave with a placeholder in it is stored as the original text
    assert any("Noordwal" in q for q in slices)
    assert report is not None
    m = report["masking"]
    assert m["enabled"] and m["by_type"]["ORG"] > 0 and m["refused_requests"] == 0
    text = repr(m).lower()
    assert "noordwal" not in text and "kwaliteitsmanager" not in text
    # stored model text is restored: no placeholder in any statement or rationale
    with db.tx(DEMO_WORKSPACE) as tx:
        stored = [
            r["t"] for r in tx.all("select statement as t from claim where scan_id = %(s)s", {"s": uuid.UUID(sid)})
        ]
        stored += [
            r["t"] for r in tx.all("select rationale as t from proposal where scan_id = %(s)s", {"s": uuid.UUID(sid)})
        ]
        stored += [
            r["t"] for r in tx.all("select text as t from topic_statement where scan_id = %(s)s", {"s": uuid.UUID(sid)})
        ]
    assert stored and not any(PLACEHOLDER.search(t) for t in stored)


def test_unchanged_rescan_makes_no_model_call(db: Database, mask_settings: Settings, detector: StaticDetector) -> None:
    switch_on(db, DICTIONARY, mask_settings)
    first = Recording(provider_from_settings(mask_settings))
    assert scan(db, mask_settings, first)[0] == "succeeded"
    asked = detector.calls
    again = Recording(provider_from_settings(mask_settings))
    assert scan(db, mask_settings, again)[0] == "succeeded"
    assert again.requests == []  # same placeholders, same requests: every answer from the cache
    assert detector.calls == asked  # recogniser spans from the cache too


def test_masking_that_cannot_run_stops_before_any_call(
    db: Database, mask_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(scan_mod, "DETECTOR_OVERRIDE", DownDetector())
    switch_on(db, DICTIONARY, mask_settings)
    rec = Recording(provider_from_settings(mask_settings))
    state, sid = scan(db, mask_settings, rec)
    assert state == "failed" and rec.requests == []
    with db.tx(DEMO_WORKSPACE) as tx:
        row = tx.one("select reason, masking from scan where id = %(s)s", {"s": uuid.UUID(sid)})
        calls = tx.one("select count(*) as n from llm_call where scan_id = %(s)s", {"s": uuid.UUID(sid)})
    assert row is not None and row["reason"].startswith("masking_unavailable")
    assert row["masking"]["stopped"] == "masking_unavailable"
    assert calls is not None and calls["n"] == 0


def test_masking_off_by_default_changes_nothing(db: Database, mask_settings: Settings, detector: Any) -> None:
    rec = Recording(provider_from_settings(mask_settings))
    state, sid = scan(db, mask_settings, rec)
    assert state == "succeeded" and not ms.is_enabled(db, DEMO_WORKSPACE)
    assert not any(PLACEHOLDER.search(r.user_content) for r in rec.requests)
    with db.tx(DEMO_WORKSPACE) as tx:
        row = tx.one("select masking from scan where id = %(s)s", {"s": uuid.UUID(sid)})
    assert row is not None and row["masking"] is None


def test_recall_trace_is_stored_without_text(db: Database, mask_settings: Settings, detector: Any) -> None:
    rec = Recording(provider_from_settings(mask_settings))
    _state, sid = scan(db, mask_settings, rec)
    with db.tx(DEMO_WORKSPACE) as tx:
        rows = tx.all("select trace from proposal where scan_id = %(s)s", {"s": uuid.UUID(sid)})
    assert rows and all(r["trace"]["candidates"] for r in rows)
    sel = [r["trace"] for r in rows if "selected" in r["trace"]]
    assert sel and all(set(t["selected"]) <= set(t["candidates"]) for t in sel)
    assert all(re.fullmatch(r"[0-9a-f]{20}", k) for t in sel for k in t["candidates"])


# --- API -------------------------------------------------------------------------------------------


def client_for(settings: Settings) -> WsClient:
    auth.throttle.reset()
    c = WsClient(create_app(settings), base_url="https://testserver")
    assert c.post("/v1/session", json={"password": PASSWORD}).status_code == 200
    return c


def test_api_setting_entries_test_field_report_and_model_view(
    db: Database, mask_settings: Settings, detector: Any
) -> None:
    c = client_for(mask_settings)
    info = c.get("/v1/masking").json()
    assert info["enabled"] is False and info["available"] is True and info["may_switch"] is True
    assert c.put("/v1/masking", json={"enabled": True}).json()["enabled"] is True
    r = c.post("/v1/masking/entries", json={"list": "dictionary", "term": "Noordwal", "kind": "org"})
    assert r.status_code == 201, r.text
    entry = r.json()
    assert entry["kind"] == "ORG"
    assert (
        c.post("/v1/masking/entries", json={"list": "dictionary", "term": "backup", "kind": "ORG"}).status_code == 422
    )
    assert (
        c.post(
            "/v1/masking/entries", json={"list": "dictionary", "term": "(x", "kind": "ORG", "pattern": True}
        ).status_code
        == 422
    )
    assert (
        c.post(
            "/v1/masking/entries", json={"list": "never_mask", "term": "Functionaris Gegevensbescherming"}
        ).status_code
        == 201
    )
    t = c.post("/v1/masking/test", json={"text": "Noordwal B.V., mail jan@example.nl"}).json()
    assert "Noordwal" not in t["masked"] and "jan@example.nl" not in t["masked"] and t["counts"]["EMAIL"] == 1
    events = c.get("/v1/events?action=masking.entry_add").json()["events"]
    assert events and all("Noordwal" not in repr(e) for e in events)

    sources = configured_sources(mask_settings)
    audit = seed(db, mask_settings, sources)
    sid = start_scan(db, DEMO_WORKSPACE, mask_settings, audit, sources, "test", "fake")
    drain(db, mask_settings, provider_from_settings(mask_settings), load_packs(mask_settings.normpack_dir), sources)
    assert queue.wait_idle(db, DEMO_WORKSPACE, sid, 5) == "succeeded"
    status = c.get("/v1/scans/latest")
    assert status.status_code == 200, status.text
    assert "mask" in {st["step"] for st in status.json()["steps"]} and status.json()["masking"]["enabled"]
    rep = c.get(f"/v1/scans/{sid}/masking").json()
    assert rep["enabled"] and rep["by_type"]["ORG"] > 0 and rep["by_entry"][str(entry["id"])] > 0
    assert "noordwal" not in repr(rep).lower()
    with db.tx(DEMO_WORKSPACE) as tx:
        key = tx.one(
            "select requirement_key from proposal where scan_id = %(s)s and jsonb_array_length(quotes) > 0 "
            "order by requirement_key limit 1",
            {"s": sid},
        )
    assert key is not None
    view = c.get(f"/v1/requirements/{key['requirement_key']}/model-view").json()
    assert view["masked"] and view["available"] and view["passages"]
    for p in view["passages"]:
        assert normalise(p["original"]).text != normalise(p["masked"]).text or "Noordwal" not in p["original"]
        assert "Noordwal" not in p["masked"]
    # removing an entry keeps the scan's own view: the entry ids are in the scan record
    assert c.delete(f"/v1/masking/entries/{entry['id']}").status_code == 204
    again = c.get(f"/v1/requirements/{key['requirement_key']}/model-view").json()
    assert again["passages"] == view["passages"]


def test_api_roles(db: Database, mask_settings: Settings, roles: dict[str, TestClient], detector: Any) -> None:
    # The roles fixture runs against its own OIDC settings; the masking key is not needed for these checks.
    owner, consultant, viewer = roles["owner"], roles["consultant"], roles["viewer"]
    assert consultant.put("/v1/masking", json={"enabled": False}).status_code == 403
    assert viewer.post("/v1/masking/entries", json={"list": "never_mask", "term": "CISO"}).status_code == 403
    assert consultant.post("/v1/masking/entries", json={"list": "never_mask", "term": "CISO"}).status_code == 201
    seen = viewer.get("/v1/masking").json()
    assert seen["dictionary"] == [] and seen["never_mask"] == [] and seen["may_edit"] is False
    assert len(owner.get("/v1/masking").json()["never_mask"]) == 1
    # without a key and a recogniser on this instance, switching on is refused rather than failing scans
    assert owner.put("/v1/masking", json={"enabled": True}).status_code == 409
