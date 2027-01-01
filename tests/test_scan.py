"""End-to-end scan on the synthetic set with the gold fake provider (demo-evaluation: deterministic check)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import psycopg
import pytest
import yaml
from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, WsClient
from theauditflow.analysis.quotes import verify_quote
from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import REPO_ROOT, Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import GLOBAL_TABLES, Database
from theauditflow.llm.select import provider_from_settings
from theauditflow.packs.loader import load_packs
from theauditflow.store import DEMO_WORKSPACE, ActiveScan, seed, start_scan
from theauditflow.worker import queue
from theauditflow.worker.main import drain

FILES = REPO_ROOT / "eval/demo/documents/files"
EXPECTED = yaml.safe_load((REPO_ROOT / "eval/demo/expected.yaml").read_text(encoding="utf-8"))
SAMPLE = yaml.safe_load((REPO_ROOT / "eval/demo/sample.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def scan_settings(make_settings: Callable[..., Settings], db: Database) -> Settings:
    return make_settings(
        data_mode="scan",
        database_url=db.url,
        folder_source_enabled=True,
        folder_source_path=f"{FILES / 'nextcloud'},{FILES / 'drive'}",
    )


def run_scan(db: Database, settings: Settings) -> str:
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    scan_id = start_scan(db, DEMO_WORKSPACE, settings, audit, sources, "test", "fake")
    drain(db, settings, provider_from_settings(settings), load_packs(settings.normpack_dir), sources)
    return queue.wait_idle(db, DEMO_WORKSPACE, scan_id, 5)


@pytest.fixture
def scanned(db: Database, scan_settings: Settings) -> TestClient:
    assert run_scan(db, scan_settings) == "succeeded"
    auth.throttle.reset()
    client = WsClient(create_app(scan_settings), base_url="https://testserver")
    assert client.post("/v1/session", json={"password": PASSWORD}).status_code == 200
    return client


def gold_ids(o: dict[str, Any]) -> dict[str, str]:
    """Pipeline document id -> gold id (D1, N2, ...), by source folder and file name."""
    out = {}
    for d in o["documents"]:
        folder = "nextcloud" if d["source_id"] == "folder-nextcloud" else "drive"
        out[d["id"]] = next(gid for gid, rel in EXPECTED["files"].items() if rel == f"{folder}/{d['name']}")
    return out


def test_counts_groups_and_statuses(scanned: TestClient) -> None:
    o = scanned.get("/v1/overview").json()
    assert o["data_origin"] == "scan"
    ids = gold_ids(o)
    counts = {
        s["id"].removeprefix("folder-"): {
            "seen": s["seen"],
            "read": s["read"],
            "skipped": s["skipped"],
            "skipped_by_reason": {r["reason"]: r["count"] for r in s["skipped_by_reason"]},
        }
        for s in o["sources"]
    }
    assert counts == EXPECTED["counts"]
    groups = [
        {"kind": g["kind"], "primary": ids[g["primary_document_id"]], "members": [ids[m] for m in g["document_ids"]]}
        for g in o["duplicate_groups"]
    ]
    assert groups == EXPECTED["duplicate_groups"]
    version = next(g for g in o["duplicate_groups"] if g["kind"] == "version")
    assert any("12 tekens" in d and "8 tekens" in d for d in version["differences"])
    assert any("2 februari 2024" in d for d in version["differences"])


def test_contradictions_and_links(scanned: TestClient) -> None:
    o = scanned.get("/v1/overview").json()
    ids = gold_ids(o)
    found = {
        (c["topic_key"], frozenset({ids[c["a"]["document_id"]], ids[c["b"]["document_id"]]}))
        for c in o["contradictions"]
    }
    expected = {(c["topic"], frozenset(c["documents"])) for c in EXPECTED["contradictions"].values()}
    assert found == expected
    assert not any(frozenset(p) in {f for _, f in found} for p in EXPECTED["not_contradictions"])
    links = {k for c in o["contradictions"] for k in c["requirement_keys"]}
    wanted = {
        f"{pack}:{clause}"
        for pack, reqs in EXPECTED["requirements"].items()
        for clause, r in reqs.items()
        if "contradiction" in r
    }
    assert links == wanted


def test_states_priorities_actions_match_the_gold_set(scanned: TestClient, client: TestClient) -> None:
    scan = scanned.get("/v1/overview").json()
    client.post("/v1/session", json={"password": PASSWORD})
    gold = client.get("/v1/overview").json()  # sample mode: the same answers, fixed
    for got, want in ((scan, gold),):
        g = {r["key"]: (r["proposed_state"], r["priority"], r["basis"]) for r in want["triage"]["requirements"]}
        s = {r["key"]: (r["proposed_state"], r["priority"], r["basis"]) for r in got["triage"]["requirements"]}
        assert s == g
    for pack, reqs in EXPECTED["requirements"].items():
        for clause, r in reqs.items():
            state = next(x["proposed_state"] for x in scan["triage"]["requirements"] if x["key"] == f"{pack}:{clause}")
            assert state in r["accepted"], (pack, clause, state)
    kinds = sorted((a["type"], a["source_type"]) for a in scan["preparation"]["actions"])
    assert kinds == sorted((a["type"], a["source_type"]) for a in gold["preparation"]["actions"])
    roles = {g["role"]: g["count"] for g in scan["preparation"]["questions_by_role"]}
    assert roles == {g["role"]: g["count"] for g in gold["preparation"]["questions_by_role"]}
    asked = {q["requirement_key"] for g in scan["preparation"]["questions_by_role"] for q in g["questions"]}
    assert set(EXPECTED["interview_question_for"]) <= asked
    ids = gold_ids(scan)
    unreadable = [ids[a["source_key"]] for a in scan["preparation"]["actions"] if a["type"] == "read_by_hand"]
    assert unreadable == EXPECTED["read_by_hand"]
    assert sum(1 for a in scan["preparation"]["actions"] if a["type"] == "resolve_contradiction") == 5


def test_landscape_topics(scanned: TestClient) -> None:
    o = scanned.get("/v1/overview").json()
    spoken = {t["key"] for t in o["landscape"]["topics"] if t["statements"]}
    assert set(EXPECTED["topics_with_statements"]) <= spoken
    assert {t["key"] for t in o["landscape"]["silent_topics"]} == set(EXPECTED["silent_topics"])


def test_every_stored_quote_is_a_slice_of_its_passage(scanned: TestClient, db: Database) -> None:
    with db.tx(DEMO_WORKSPACE) as tx:
        claims = tx.all(
            "select p.text, c.quote_start, c.quote_end from claim c join passage p on p.workspace_id = c.workspace_id "
            "and p.version_id = c.version_id and p.ordinal = c.ordinal where c.workspace_id = %(ws)s"
        )
        props = tx.all("select quotes from proposal where workspace_id = %(ws)s")
        passages = {(str(r["version_id"]), r["ordinal"]): r["text"] for r in tx.all("select * from passage")}
    assert claims
    for c in claims:
        piece = c["text"][c["quote_start"] : c["quote_end"]]
        assert verify_quote(c["text"], piece) is not None
    for p in props:
        for q in p["quotes"]:
            text = passages[(q["version_id"], q["ordinal"])]
            assert 20 <= len(text[q["start"] : q["end"]]) <= 600


def test_no_file_bytes_are_stored(scanned: TestClient, admin: Database) -> None:
    with admin.connect() as conn:  # a superuser: sees every workspace's rows
        binary = conn.execute(
            "select table_name, column_name from information_schema.columns "
            "where table_schema = 'public' and data_type = 'bytea'"
        ).fetchall()
        # The one binary column is the organisation's logo, uploaded by its owner; never a source document.
        assert binary == [{"table_name": "workspace_style", "column_name": "logo"}]
        tables = [r["tablename"] for r in conn.execute("select tablename from pg_tables where schemaname = 'public'")]
        for table in tables:
            for row in conn.execute(f"select * from {table}").fetchall():  # type: ignore[arg-type]
                for value in row.values():
                    text = str(value)
                    for signature in ("%PDF-", "PK\x03\x04", "\x89PNG", "word/document.xml", "xl/worksheets"):
                        assert signature not in text, (table, signature)


def test_scan_status_per_document(scanned: TestClient) -> None:
    latest = scanned.get("/v1/scans/latest").json()
    assert latest["state"] == "succeeded"
    assert [s["step"] for s in latest["steps"]] == [
        "extract",
        "dedup",
        "claims",
        "landscape",
        "contradictions",
        "triage",
        "prepare",
    ]
    status = {
        d["name"]: (d["status"], d["skip_reason"]) for d in latest["documents"] if d["source_id"] == "folder-nextcloud"
    }
    assert status["Getekende verklaring.pdf"] == ("unreadable", "no_text_layer")
    assert status["logo.png"] == ("skipped", "unsupported_type")
    drive = {
        d["name"]: (d["status"], d["skip_reason"]) for d in latest["documents"] if d["source_id"] == "folder-drive"
    }
    assert drive["Back-upprocedure.pdf"] == ("skipped", "duplicate_exact")
    assert latest["llm_calls"] > 0 and latest["failed_calls"] == 0
    assert scanned.get(f"/v1/scans/{latest['id']}").json()["id"] == latest["id"]
    assert scanned.get("/v1/scans/not-a-uuid").status_code == 404


def test_second_scan_reuses_versions_and_cached_answers(
    scanned: TestClient, db: Database, scan_settings: Settings
) -> None:
    assert run_scan(db, scan_settings) == "succeeded"
    latest = scanned.get("/v1/scans/latest").json()
    assert latest["llm_calls"] == 0 and latest["cached_calls"] > 0
    with db.tx(DEMO_WORKSPACE) as tx:
        versions = tx.one("select count(*) as n from document_version where workspace_id = %(ws)s")
        scans = tx.one("select count(*) as n from proposal where workspace_id = %(ws)s")
    assert versions is not None and versions["n"] == 17  # one per fetched file; the png is never fetched
    assert scans is not None and scans["n"] == 2 * 27  # a new scan adds proposals, never replaces them


def test_one_active_scan(db: Database, scan_settings: Settings) -> None:
    sources = configured_sources(scan_settings)
    audit = seed(db, scan_settings, sources)
    first = start_scan(db, DEMO_WORKSPACE, scan_settings, audit, sources, "test", "fake")
    with pytest.raises(ActiveScan) as exc:
        start_scan(db, DEMO_WORKSPACE, scan_settings, audit, sources, "test", "fake")
    assert exc.value.scan_id == str(first)


def test_api_start_scan_and_conflict(db: Database, scan_settings: Settings) -> None:
    auth.throttle.reset()
    client = WsClient(create_app(scan_settings), base_url="https://testserver")
    client.post("/v1/session", json={"password": PASSWORD})
    before = client.get("/v1/overview").json()
    assert before["capabilities"]["start_scan"] is True
    assert {r["proposed_state"] for r in before["triage"]["requirements"]} == {"not_assessed"}
    r = client.post("/v1/scans")
    assert r.status_code == 202
    again = client.post("/v1/scans")
    assert again.status_code == 409 and again.json()["code"] == "scan_active"
    drain(
        db,
        scan_settings,
        provider_from_settings(scan_settings),
        load_packs(scan_settings.normpack_dir),
        configured_sources(scan_settings),
    )
    assert client.get(f"/v1/scans/{r.json()['id']}").json()["state"] == "succeeded"
    assert client.get("/v1/overview").json()["scan"]["id"] == r.json()["id"]


def test_sample_mode_refuses_scans(signed_in: TestClient) -> None:
    r = signed_in.post("/v1/scans")
    assert r.status_code == 409 and r.json()["code"] == "scans_off"


def test_decisions_survive_a_restart(scanned: TestClient, scan_settings: Settings) -> None:
    key = "iso27001-2022:A.8.28"
    audit = scanned.get("/v1/overview").json()["audit_id"]
    r = scanned.post(
        f"/v1/audits/{audit}/requirements/{key}/decisions",
        json={"state": "not_applicable", "note": "No software is developed."},
    )
    assert r.status_code == 200
    auth.throttle.reset()
    fresh = WsClient(create_app(scan_settings), base_url="https://testserver")  # a new process, same database
    fresh.post("/v1/session", json={"password": PASSWORD})
    o = fresh.get("/v1/overview").json()
    assert o["capabilities"]["decisions_kept"] == "database"
    req = next(x for x in o["triage"]["requirements"] if x["key"] == key)
    assert req["effective_state"] == "not_applicable" and req["decisions"][0]["note"] == "No software is developed."


def test_decisions_and_events_are_append_only(scanned: TestClient, db: Database, admin: Database) -> None:
    audit = scanned.get("/v1/overview").json()["audit_id"]
    scanned.post(f"/v1/audits/{audit}/requirements/iso27001-2022:9.2.2/decisions", json={"state": None, "note": "seen"})
    for table in ("decision", "event"):
        # The application role inside its workspace, and a superuser past row-level security: both refused.
        with pytest.raises(psycopg.errors.RaiseException), db.tx(DEMO_WORKSPACE) as tx:
            tx.execute(f"update {table} set actor = 'x' where workspace_id = %(ws)s")
        with pytest.raises(psycopg.errors.RaiseException), db.tx(DEMO_WORKSPACE) as tx:
            tx.execute(f"delete from {table} where workspace_id = %(ws)s")
        with pytest.raises(psycopg.errors.RaiseException), admin.connect() as conn:
            conn.execute(f"update {table} set actor = 'x'")  # type: ignore[arg-type]
        with pytest.raises(psycopg.errors.RaiseException), admin.connect() as conn:
            conn.execute(f"delete from {table}")  # type: ignore[arg-type]


def test_every_table_carries_a_workspace(db: Database) -> None:
    with db.connect() as conn:
        tables = {r["tablename"] for r in conn.execute("select tablename from pg_tables where schemaname = 'public'")}
        with_ws = {
            r["table_name"]
            for r in conn.execute(
                "select table_name from information_schema.columns where table_schema = 'public' "
                "and column_name = 'workspace_id' and is_nullable = 'NO'"
            )
        }
    assert tables - GLOBAL_TABLES <= with_ws, tables - GLOBAL_TABLES - with_ws


def test_interrupted_scan_is_closed_and_an_expired_lease_is_claimed_again(
    db: Database, scan_settings: Settings
) -> None:
    sources = configured_sources(scan_settings)
    audit = seed(db, scan_settings, sources)
    scan_id = start_scan(db, DEMO_WORKSPACE, scan_settings, audit, sources, "test", "fake")
    job = queue.claim(db, "dead-worker")
    assert job is not None
    with db.global_tx() as conn:  # the worker died: its lease runs out
        conn.execute("update job set lease_until = now() - interval '1 second' where id = %s", [job["id"]])
        conn.execute("update job set state = 'done' where id <> %s", [job["id"]])
    again = queue.claim(db, "new-worker")
    assert again is not None and again["id"] == job["id"] and again["attempts"] == 2
    # A scan without any job left that can run it is closed.
    with db.global_tx() as conn:
        conn.execute("update job set state = 'failed' where scan_id = %s", [scan_id])
    assert queue.close_interrupted(db) == [scan_id]
    with db.tx(DEMO_WORKSPACE) as tx:
        row = tx.one("select state, reason from scan where workspace_id = %(ws)s and id = %(id)s", {"id": scan_id})
    assert row == {"state": "failed", "reason": "interrupted"}


def test_over_budget_stops_before_any_call(db: Database, make_settings: Callable[..., Settings]) -> None:
    settings = make_settings(
        data_mode="scan",
        database_url=db.url,
        folder_source_enabled=True,
        folder_source_path=f"{FILES / 'nextcloud'},{FILES / 'drive'}",
        token_budget=1000,
    )
    assert run_scan(db, settings) == "failed"
    with db.tx(DEMO_WORKSPACE) as tx:
        row = tx.one("select reason from scan where workspace_id = %(ws)s")
        calls = tx.one("select count(*) as n from llm_call where workspace_id = %(ws)s")
    assert row is not None and row["reason"].startswith("over_budget")
    assert calls == {"n": 0}


def test_gold_set_and_expected_file_agree() -> None:
    for std in SAMPLE["standards"]:
        reqs = EXPECTED["requirements"][std["pack"]]
        assert set(std["requirements"]) == set(reqs)
        for clause, answer in std["requirements"].items():
            assert answer["state"] in reqs[clause]["accepted"], (std["pack"], clause)


def test_chosen_primary_takes_effect_at_the_next_scan(
    scanned: TestClient, db: Database, scan_settings: Settings
) -> None:
    o = scanned.get("/v1/overview").json()
    assert o["capabilities"]["choose_primary"] is True
    g = next(g for g in o["duplicate_groups"] if g["kind"] == "version")
    old, other = g["primary_document_id"], next(d for d in g["document_ids"] if d != g["primary_document_id"])
    r = scanned.post(f"/v1/documents/{other}/primary", json={"note": "The signed version."})
    assert r.status_code == 200, r.text
    assert r.json()["primary_document_id"] == old and r.json()["chosen_primary_document_id"] == other
    assert run_scan(db, scan_settings) == "succeeded"
    o2 = scanned.get("/v1/overview").json()
    g2 = next(x for x in o2["duplicate_groups"] if other in x["document_ids"])
    assert g2["primary_document_id"] == other and g2["document_ids"][0] == other
    docs = {d["id"]: d for d in o2["documents"]}
    assert docs[other]["primary"] and not docs[old]["primary"]
    lone = next(d["id"] for d in o2["documents"] if d["duplicate_group"] is None)
    assert scanned.post(f"/v1/documents/{lone}/primary", json={}).status_code == 422
    assert scanned.post("/v1/documents/nope/primary", json={}).status_code == 404
    events = scanned.get("/v1/events", params={"action": "document.primary"}).json()["events"]
    assert [(e["actor"], e["object_id"]) for e in events] == [("demo", other)]


def test_scans_of_two_workspaces_stay_apart(scanned: TestClient, db: Database, admin: Database) -> None:
    b = scanned.post("/v1/workspaces", json={"name": "Second client"}).json()["id"]
    in_b = WsClient(scanned.app, base_url="https://testserver", cookies=scanned.cookies)
    in_b.ws = b
    assert in_b.get("/v1/overview").json()["scan"]["state"] == "none"  # A's scan is not B's
    assert in_b.get("/v1/scans/latest").status_code == 404
    a_scan = scanned.get("/v1/scans/latest").json()["id"]
    assert in_b.get(f"/v1/scans/{a_scan}").status_code == 404
    with admin.connect() as conn:
        per_ws = conn.execute("select workspace_id, count(*) as n from proposal group by workspace_id").fetchall()
    assert [str(r["workspace_id"]) for r in per_ws] == [str(DEMO_WORKSPACE)]
