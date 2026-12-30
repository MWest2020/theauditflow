"""Rescans reuse what did not change; any pack on disk can be in scope; a workspace can be deleted on request."""

from __future__ import annotations

import shutil
import uuid
from collections.abc import Callable
from pathlib import Path

import pytest

from theauditflow.cli import parse_scope
from theauditflow.config import REPO_ROOT, Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.llm.select import provider_from_settings
from theauditflow.packs.loader import check_pack_file, discover_pack_ids, load_packs
from theauditflow.store import DEMO_WORKSPACE, delete_workspace, get_audit, seed, set_scope, start_scan
from theauditflow.worker import queue
from theauditflow.worker.main import drain

FILES = REPO_ROOT / "eval/demo/documents/files"
PACKS = REPO_ROOT / "normpacks"


@pytest.fixture
def files(tmp_path: Path) -> Path:
    shutil.copytree(FILES, tmp_path / "files")
    return tmp_path / "files"


@pytest.fixture
def scan_settings(make_settings: Callable[..., Settings], db: Database, files: Path) -> Settings:
    return make_settings(
        data_mode="scan",
        database_url=db.url,
        folder_source_enabled=True,
        folder_source_path=f"{files / 'nextcloud'},{files / 'drive'}",
    )


def run_scan(db: Database, settings: Settings) -> uuid.UUID:
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    scan_id = start_scan(db, DEMO_WORKSPACE, settings, audit, sources, "test", "fake")
    drain(db, settings, provider_from_settings(settings), load_packs(settings.normpack_dir), sources)
    assert queue.wait_idle(db, DEMO_WORKSPACE, scan_id, 5) == "succeeded"
    return scan_id


def paid_calls(db: Database, scan_id: uuid.UUID) -> dict[str, int]:
    """Model calls a scan paid for, per role (answers from the cache cost nothing)."""
    with db.tx(DEMO_WORKSPACE) as tx:
        rows = tx.all(
            "select role, count(*) filter (where not cached) as n from llm_call where workspace_id = %(ws)s "
            "and scan_id = %(s)s group by role",
            {"s": scan_id},
        )
    return {r["role"]: int(r["n"]) for r in rows}


# --- incremental rescans ---------------------------------------------------------------------------


def test_a_rescan_reads_only_the_changed_document_again(db: Database, scan_settings: Settings, files: Path) -> None:
    first = run_scan(db, scan_settings)
    assert paid_calls(db, first)["claims"] == 14  # every primary document read once
    changed = files / "nextcloud" / "Directiebeoordeling 2025.md"
    changed.write_text(changed.read_text(encoding="utf-8") + "\nDit verslag is besproken met de staf.\n", "utf-8")
    second = run_scan(db, scan_settings)
    paid = paid_calls(db, second)
    assert paid.get("claims", 0) == 1  # only the changed document is read again
    with db.tx(DEMO_WORKSPACE) as tx:
        topics = tx.all(
            "select distinct c.topic from claim c join document d on d.workspace_id = c.workspace_id "
            "and d.id = c.document_id where c.workspace_id = %(ws)s and c.scan_id = %(s)s and d.name = %(n)s",
            {"s": second, "n": changed.name},
        )
    # A summary or comparison is paid for again only for a topic the changed document has claims in.
    assert paid.get("summarize", 0) <= len(topics)
    assert paid.get("compare", 0) <= len(topics)


def test_a_rescan_without_changes_pays_for_nothing(db: Database, scan_settings: Settings) -> None:
    run_scan(db, scan_settings)
    assert sum(paid_calls(db, run_scan(db, scan_settings)).values()) == 0


def test_claim_ids_do_not_depend_on_other_documents() -> None:
    from theauditflow.analysis.pipeline import QuoteRef, claim_id

    q = QuoteRef("dA", "v1", 3, 10, 50, "x" * 40)
    assert claim_id("dA", q) == claim_id("dA", q) and claim_id("dA", q).startswith("K")
    assert claim_id("dA", q) != claim_id("dB", q)
    assert len(claim_id("dA", q, 12)) == 12


# --- any standard as a pack ------------------------------------------------------------------------


def test_every_pack_on_disk_is_found_and_linted() -> None:
    assert {"iso27001-2022", "iso9001-2015", "demo-baseline-1"} <= set(discover_pack_ids(PACKS))
    packs = load_packs(PACKS)
    assert len(packs["demo-baseline-1"].requirements) == 12


def test_a_new_pack_file_is_checked_before_it_is_added(tmp_path: Path) -> None:
    pack, problems = check_pack_file(PACKS / "demo-baseline-1" / "pack.yaml")
    assert pack is not None and problems == []
    d = tmp_path / "my-framework"
    d.mkdir()
    text = (PACKS / "demo-baseline-1" / "pack.yaml").read_text(encoding="utf-8")
    (d / "pack.yaml").write_text(text, encoding="utf-8")
    assert check_pack_file(d / "pack.yaml")[0] is None  # id and directory differ
    bad = text.replace("id: demo-baseline-1", "id: my-framework").replace(
        "Is there a written security policy that management approved, with a date or version?",
        "The organisation shall have a written security policy.",
    )
    (d / "pack.yaml").write_text(bad, encoding="utf-8")
    pack, problems = check_pack_file(d / "pack.yaml")
    assert pack is None and "not in our own words" in problems[0]


def test_scope_takes_whole_packs_or_clauses_in_pack_order() -> None:
    packs = load_packs(PACKS)
    scope = parse_scope(["demo-baseline-1", "iso9001-2015:9.2,4.3"], packs)
    assert scope["demo-baseline-1"][0] == "DB-01" and len(scope["demo-baseline-1"]) == 12
    assert scope["iso9001-2015"] == ["4.3", "9.2"]
    with pytest.raises(ValueError, match="no pack"):
        parse_scope(["nope"], packs)
    with pytest.raises(ValueError, match="no requirement"):
        parse_scope(["iso9001-2015:99.9"], packs)


def test_a_third_standard_is_scanned_end_to_end(db: Database, scan_settings: Settings) -> None:
    packs = load_packs(PACKS)
    seed(db, scan_settings, configured_sources(scan_settings))
    with db.tx(DEMO_WORKSPACE) as tx:
        set_scope(tx, parse_scope(["demo-baseline-1", "iso27001-2022:5.2"], packs), scan_settings.sample_dir)
    scan_id = run_scan(db, scan_settings)  # seeding again keeps the operator's scope
    with db.tx(DEMO_WORKSPACE) as tx:
        assert set(get_audit(tx).scope) == {"demo-baseline-1", "iso27001-2022"}
        keys = [
            r["requirement_key"]
            for r in tx.all(
                "select requirement_key from proposal where workspace_id = %(ws)s and scan_id = %(s)s",
                {"s": scan_id},
            )
        ]
        set_scope(tx, None, scan_settings.sample_dir)  # back to the demo scope
        assert set(get_audit(tx).scope) == {"iso27001-2022", "iso9001-2015"}
    assert sorted(keys) == sorted([f"demo-baseline-1:DB-{i:02d}" for i in range(1, 13)] + ["iso27001-2022:5.2"])


# --- deletion on request ---------------------------------------------------------------------------


def test_a_workspace_is_deleted_on_request_and_only_that_one(
    db: Database, admin: Database, scan_settings: Settings
) -> None:
    run_scan(db, scan_settings)
    other = uuid.uuid4()
    with db.global_tx() as conn:
        conn.execute("insert into workspace (id, name) values (%s, 'Other client')", [other])
    with db.tx(other) as tx:
        tx.execute(
            "insert into audit (workspace_id, id, name, scope) values (%(ws)s, %(id)s, 'x', '{}')", {"id": other}
        )
    with db.tx(DEMO_WORKSPACE) as tx:
        tx.execute(
            "insert into decision (workspace_id, target_type, target_key, field, value, note, actor) "
            "values (%(ws)s, 'requirement', 'iso27001-2022:5.2', 'state', 'conform', 'Seen the signed policy.', 'demo')"
        )
    with pytest.raises(Exception, match="append-only"), db.tx(DEMO_WORKSPACE) as tx:
        tx.execute("delete from decision where workspace_id = %(ws)s")  # never outside a workspace deletion
    counted = delete_workspace(db, DEMO_WORKSPACE, really=False)
    assert counted["decision"] == 1
    assert counted["passage"] > 0 and counted["proposal"] > 0 and counted["llm_result"] > 0
    with admin.connect() as conn:
        assert conn.execute("select count(*) as n from passage").fetchone()["n"] == counted["passage"]  # only counted
    deleted = delete_workspace(db, DEMO_WORKSPACE, really=True)
    assert deleted["passage"] == counted["passage"] and deleted.get("decision", 0) == counted.get("decision", 0)
    with admin.connect() as conn:
        for table in ("passage", "document", "scan", "proposal", "claim", "llm_result", "llm_call", "membership"):
            n = conn.execute(f"select count(*) as n from {table} where workspace_id = %s", [DEMO_WORKSPACE]).fetchone()
            assert n["n"] == 0, table
        assert conn.execute("select count(*) as n from audit where workspace_id = %s", [other]).fetchone()["n"] == 1
        name = conn.execute("select name from workspace where id = %s", [DEMO_WORKSPACE]).fetchone()["name"]
    assert name == "Deleted workspace"


# --- token allowance -------------------------------------------------------------------------------


def test_usage_comes_off_the_grant_that_expires_first(db: Database, scan_settings: Settings) -> None:
    from datetime import UTC, datetime, timedelta

    from theauditflow.allowance import balance, grant

    sources = configured_sources(scan_settings)
    scan_id = start_scan(db, DEMO_WORKSPACE, scan_settings, seed(db, scan_settings, sources), sources, "t", "fake")
    now = datetime.now(UTC)
    with db.tx(DEMO_WORKSPACE) as tx:
        assert balance(tx).metered is False  # no grants: not metered
        grant(tx, "topup", 1_000, now=now - timedelta(days=1))
        grant(tx, "monthly", 500, now=now - timedelta(days=1), valid_until=now + timedelta(days=3))
        grant(tx, "scan", 300, now=now - timedelta(days=40), valid_until=now - timedelta(days=2))  # expired
        tx.execute(
            "insert into llm_call (workspace_id, scan_id, role, provider, model_id, prompt_version, input_tokens, "
            "output_tokens, stop_reason, outcome, cached, at) values (%(ws)s, %(s)s, 'claims', 'fake', 'm', 'v', "
            "600, 100, 'end_turn', 'ok', false, %(at)s)",
            {"s": scan_id, "at": now - timedelta(hours=1)},
        )
        b = balance(tx, now)
    left = {g.kind: g.left for g in b.grants}
    assert left == {"monthly": 0, "topup": 800, "scan": 300}  # 700 used: 500 monthly first, then 200 top-up
    assert b.remaining == 800 and b.used == 700 and b.unmetered_use == 0


def test_a_scan_stops_when_the_allowance_runs_out_and_starts_none_without_it(
    db: Database, scan_settings: Settings
) -> None:
    from theauditflow.allowance import balance, grant
    from theauditflow.store import AllowanceExhausted

    sources = configured_sources(scan_settings)
    audit = seed(db, scan_settings, sources)
    with db.tx(DEMO_WORKSPACE) as tx:
        grant(tx, "scan", 20_000, "a small allowance")
    scan_id = start_scan(db, DEMO_WORKSPACE, scan_settings, audit, sources, "test", "fake")
    drain(db, scan_settings, provider_from_settings(scan_settings), load_packs(scan_settings.normpack_dir), sources)
    assert queue.wait_idle(db, DEMO_WORKSPACE, scan_id, 5) == "partial"  # ran until the allowance was used
    with db.tx(DEMO_WORKSPACE) as tx:
        row = tx.one("select token_budget, allowance_limited, reason from scan where id = %(s)s", {"s": scan_id})
        assert row is not None and row["allowance_limited"] and row["token_budget"] == 20_000
        assert "budget_exhausted" in row["reason"]
        left = balance(tx).remaining
        assert 0 <= left < 5_000  # a call that would not fit is not made
        tx.execute(
            "insert into llm_call (workspace_id, scan_id, role, provider, model_id, prompt_version, input_tokens, "
            "output_tokens, stop_reason, outcome, cached) values (%(ws)s, %(s)s, 'claims', 'fake', 'm', 'v', "
            "%(n)s, 0, 'end_turn', 'ok', false)",
            {"s": scan_id, "n": left},
        )
    with pytest.raises(AllowanceExhausted):
        start_scan(db, DEMO_WORKSPACE, scan_settings, audit, sources, "test", "fake")


def test_a_subscription_gets_its_month_once(db: Database, scan_settings: Settings) -> None:
    from datetime import UTC, datetime

    from theauditflow.allowance import balance, ensure_monthly, set_monthly

    seed(db, scan_settings, configured_sources(scan_settings))
    assert ensure_monthly(db, DEMO_WORKSPACE) is None  # no subscription
    assert set_monthly(db, DEMO_WORKSPACE, 25_000_000)
    jan = datetime(2027, 1, 15, tzinfo=UTC)
    assert ensure_monthly(db, DEMO_WORKSPACE, jan) is not None
    assert ensure_monthly(db, DEMO_WORKSPACE, jan) is None  # once per calendar month
    with db.tx(DEMO_WORKSPACE) as tx:
        g = balance(tx, jan).grants[0]
    assert g.tokens == 25_000_000 and g.valid_until == datetime(2027, 4, 1, tzinfo=UTC)  # January plus two months


def test_selection_parts_follow_the_document_so_a_change_stays_in_its_part() -> None:
    from theauditflow.analysis.pipeline import PassageRef, _chunks

    def refs(changed: str = "") -> list[PassageRef]:
        return [
            PassageRef(f"d{d}", "v", i, "", ("x" * 900) + (changed if d == 7 and i == 0 else ""))
            for d in range(40)
            for i in range(4)
        ]

    before, after = _chunks(refs(), 30_000), _chunks(refs(" edited"), 30_000)
    assert len(before) > 3 and len(before) == len(after)
    differ = [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]
    assert len(differ) == 1  # only the part that holds document d7
    assert {p.document_id for part in before for p in part if p.document_id == "d7"} == {"d7"}
    assert all(len({p.document_id for p in part if p.document_id == "d7"}) <= 1 for part in before)


def test_selection_remembers_and_reads_only_new_passages() -> None:
    from typing import Any

    from theauditflow.analysis import pipeline as pl
    from theauditflow.packs.loader import PackRequirement

    req = PackRequirement(
        clause="DB-06",
        theme="Continuity",
        label="Backups",
        question="Are backups made on a schedule?",
        documented_information_required=False,
    )
    item = pl.ScopeItem("demo-baseline-1:DB-06", "demo-baseline-1", "Demo baseline", req)
    asked: list[list[str]] = []

    def call(p: Any, content: str, meta: dict[str, Any], shared: int = 0) -> dict[str, Any]:
        texts = {pid: x["text"] for pid, x in meta["passages"].items()}
        asked.append(sorted(texts.values()))
        return {"passage_ids": [pid for pid, t in texts.items() if "back-up" in t][:24]}

    class Memory:
        def __init__(self) -> None:
            self.data: dict[str, dict[str, bool]] = {}

        def get(self, key: str) -> dict[str, bool] | None:
            return self.data.get(key)

        def put(self, key: str, seen: dict[str, bool]) -> None:
            self.data[key] = seen

    def passages(edit: str = "") -> list[pl.PassageRef]:
        out = []
        for i in range(30):
            text = f"Passage {i}: " + ("De back-up draait dagelijks." if i % 5 == 0 else "Iets anders.")
            out.append(pl.PassageRef(f"d{i % 6}", "v", i, "", text + (edit if i == 7 else "")))
        return out

    names = {f"d{i}": f"Doc {i}" for i in range(6)}
    mem = Memory()
    first = pl.select_with_memory(call, item, passages(), names, 24, pl.Counters(), mem)
    assert len(asked) == 1 and [p.ordinal for p in first] == [0, 5, 10, 15, 20, 25]
    again = pl.select_with_memory(call, item, passages(), names, 24, pl.Counters(), mem)
    assert len(asked) == 1 and again == first  # nothing new: no call, the same passages
    edited = pl.select_with_memory(call, item, passages(" Bijgewerkt."), names, 24, pl.Counters(), mem)
    assert len(asked) == 2 and asked[1] == ["Passage 7: Iets anders. Bijgewerkt."]  # only the changed one
    assert [p.ordinal for p in edited] == [0, 5, 10, 15, 20, 25]
