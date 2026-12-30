"""Ingest first, then the model step, and the model's spend (openspec/changes/add-ingest-first).

An ingest-only scan reads, extracts and dedups without any model call and ends `ingested`; the model step
on it gives the same proposals as a full scan; the per-scan masking choice never lowers the owner's
setting; billed calls record their cost per call, per scan and per month, and the monthly cap refuses new
cloud scans and stops a running one."""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest

from tests.conftest import PASSWORD, WsClient
from tests.test_masking_scan import DICTIONARY, EMAIL, SECRET, Recording, states, switch_on
from tests.test_scan import FILES
from theauditflow import spend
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
from theauditflow.store import DEMO_WORKSPACE, ScanRefused, request_model_step, seed, start_scan
from theauditflow.worker import queue
from theauditflow.worker import scan as scan_mod
from theauditflow.worker.main import drain


class NoModel:
    """A provider that fails the test on any call."""

    name = "fake"

    def complete(self, req: LlmRequest) -> LlmResponse:
        raise AssertionError(f"ingest called the model ({req.role})")


class Billed:
    """The gold answers under a billed provider's name, so the cost ledger applies."""

    name = "anthropic"

    def __init__(self, inner: LlmProvider) -> None:
        self.inner = inner
        self.calls = 0

    def complete(self, req: LlmRequest) -> LlmResponse:
        self.calls += 1
        return self.inner.complete(req)


@pytest.fixture
def scan_settings(make_settings: Callable[..., Settings], db: Database) -> Settings:
    return make_settings(
        data_mode="scan",
        database_url=db.url,
        folder_source_enabled=True,
        folder_source_path=f"{FILES / 'nextcloud'},{FILES / 'drive'}",
    )


SCAN = {
    "data_mode": "scan",
    "folder_source_enabled": True,
    "folder_source_path": f"{FILES / 'nextcloud'},{FILES / 'drive'}",
}


@pytest.fixture
def mask_settings(make_settings: Callable[..., Settings]) -> Settings:
    return make_settings(**SCAN, masking_secret=SECRET, masking_ner_url="http://openanonymiser.lantri.svc:8080")


def run(
    db: Database, settings: Settings, provider: Any, mode: str = "full", masking: str | None = None
) -> tuple[str, uuid.UUID]:
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    scan_id = start_scan(
        db, DEMO_WORKSPACE, settings, audit, sources, "test", "fake", mode=mode, masking_choice=masking
    )
    drain(db, settings, provider, load_packs(settings.normpack_dir), sources)
    return queue.wait_idle(db, DEMO_WORKSPACE, scan_id, 5), scan_id


def model_step(db: Database, settings: Settings, provider: Any, scan_id: uuid.UUID, masking: str | None = None) -> str:
    request_model_step(db, DEMO_WORKSPACE, settings, scan_id, "test", masking)
    drain(db, settings, provider, load_packs(settings.normpack_dir), configured_sources(settings))
    return queue.wait_idle(db, DEMO_WORKSPACE, scan_id, 5)


def scan_row(db: Database, scan_id: uuid.UUID) -> dict[str, Any]:
    with db.tx(DEMO_WORKSPACE) as tx:
        row = tx.one("select * from scan where workspace_id = %(ws)s and id = %(s)s", {"s": scan_id})
    assert row is not None
    return row


def groups(db: Database, scan_id: uuid.UUID) -> list[tuple[str, str, list[str]]]:
    with db.tx(DEMO_WORKSPACE) as tx:
        rows = tx.all(
            "select kind, primary_document_id, document_ids from duplicate_group where workspace_id = %(ws)s "
            "and scan_id = %(s)s order by primary_document_id",
            {"s": scan_id},
        )
    return [(r["kind"], r["primary_document_id"], r["document_ids"]) for r in rows]


# --- ingest only and the model step ---------------------------------------------------------------


def test_ingest_makes_no_model_call_and_ends_ingested(db: Database, scan_settings: Settings) -> None:
    state, sid = run(db, scan_settings, NoModel(), mode="ingest")
    assert state == "ingested"
    row = scan_row(db, sid)
    assert row["mode"] == "ingest" and row["reason"] is None and row["estimate_tokens"] > 0
    assert set(row["progress"]) == {"extract", "dedup"}  # no mask step: this instance cannot mask
    with db.tx(DEMO_WORKSPACE) as tx:
        calls = tx.one("select count(*) as n from llm_call where scan_id = %(s)s", {"s": sid})
        docs = tx.all("select status, skip_reason from scan_document where scan_id = %(s)s", {"s": sid})
        claims = tx.one("select count(*) as n from claim where scan_id = %(s)s", {"s": sid})
    assert calls is not None and calls["n"] == 0 and claims is not None and claims["n"] == 0
    assert {"read", "unreadable", "skipped"} <= {d["status"] for d in docs}
    assert any(d["skip_reason"] == "duplicate_exact" for d in docs)
    assert groups(db, sid)  # copies and versions are found without a model


def test_model_step_gives_the_same_results_as_a_full_scan(db: Database, scan_settings: Settings) -> None:
    gold = provider_from_settings(scan_settings)
    state, full = run(db, scan_settings, gold)
    assert state == "succeeded"
    state, sid = run(db, scan_settings, NoModel(), mode="ingest")
    assert state == "ingested"
    assert model_step(db, scan_settings, gold, sid) == "succeeded"
    row = scan_row(db, sid)
    assert row["model_requested_by"] == "test" and row["mode"] == "ingest"
    assert states(db, str(sid)) == states(db, str(full))
    assert groups(db, sid) == groups(db, full)


def test_model_step_refusals(db: Database, scan_settings: Settings) -> None:
    gold = provider_from_settings(scan_settings)
    _, full = run(db, scan_settings, gold)
    with pytest.raises(ScanRefused) as exc:
        request_model_step(db, DEMO_WORKSPACE, scan_settings, full, "test", None)
    assert exc.value.code == "not_ingested"
    _, older = run(db, scan_settings, NoModel(), mode="ingest")
    _, newer = run(db, scan_settings, NoModel(), mode="ingest")
    with pytest.raises(ScanRefused) as exc:
        request_model_step(db, DEMO_WORKSPACE, scan_settings, older, "test", None)
    assert exc.value.code == "not_latest"
    with pytest.raises(ScanRefused) as exc:  # this instance has no masking key or recogniser
        request_model_step(db, DEMO_WORKSPACE, scan_settings, newer, "test", "on")
    assert exc.value.code == "masking_unavailable"
    ms.set_enabled(db, DEMO_WORKSPACE, True)
    with pytest.raises(ScanRefused) as exc:  # the owner's setting is the floor
        request_model_step(db, DEMO_WORKSPACE, scan_settings, newer, "test", "off")
    assert exc.value.code == "masking_required"
    with pytest.raises(LookupError):
        request_model_step(db, DEMO_WORKSPACE, scan_settings, uuid.uuid4(), "test", None)
    ms.set_enabled(db, DEMO_WORKSPACE, False)
    small = scan_settings.model_copy(update={"token_budget": 1_000})
    with pytest.raises(ScanRefused) as exc:  # refused before queuing, so the scan can get its step later
        request_model_step(db, DEMO_WORKSPACE, small, newer, "test", None)
    assert exc.value.code == "over_budget"
    assert scan_row(db, newer)["state"] == "ingested"  # nothing was queued


def test_a_stale_ingest_job_does_not_run_the_model_step_again(db: Database, scan_settings: Settings) -> None:
    gold = provider_from_settings(scan_settings)
    _, sid = run(db, scan_settings, NoModel(), mode="ingest")
    assert model_step(db, scan_settings, gold, sid) == "succeeded"
    before = states(db, str(sid))
    packs = load_packs(scan_settings.normpack_dir)
    assert scan_mod.run_analyse(db, DEMO_WORKSPACE, sid, scan_settings, NoModel(), packs, "analyse") == "succeeded"
    assert states(db, str(sid)) == before and scan_row(db, sid)["state"] == "succeeded"


def test_masking_chosen_for_one_scan(db: Database, mask_settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(scan_mod, "DETECTOR_OVERRIDE", StaticDetector({"Kwaliteitsmanager": "PERSON"}))
    switch_on(db, DICTIONARY, mask_settings)
    ms.set_enabled(db, DEMO_WORKSPACE, False)  # the dictionary stays; the owner's setting is off
    state, sid = run(db, mask_settings, NoModel(), mode="ingest")
    assert state == "ingested"
    preview = scan_row(db, sid)["masking"]
    assert preview["preview"] is True and preview["enabled"] is False and preview["placeholders"] > 0
    rec = Recording(provider_from_settings(mask_settings))
    assert model_step(db, mask_settings, rec, sid, "on") == "succeeded"
    assert rec.requests
    for r in rec.requests:
        assert not re.search("noordwal", r.user_content, re.IGNORECASE), r.role
        assert EMAIL not in r.user_content
    assert any(PLACEHOLDER.search(r.user_content) for r in rec.requests)
    report = scan_row(db, sid)["masking"]
    assert report["enabled"] is True and not report.get("preview")
    assert scan_row(db, sid)["masking_choice"] == "on"
    assert not ms.is_enabled(db, DEMO_WORKSPACE)


def test_ingest_preview_when_the_recogniser_is_down(
    db: Database, mask_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(scan_mod, "DETECTOR_OVERRIDE", DownDetector())
    state, sid = run(db, mask_settings, NoModel(), mode="ingest")
    assert state == "ingested"
    row = scan_row(db, sid)
    assert row["masking"] == {"stopped": "masking_unavailable", "enabled": False, "preview": True}
    assert "mask" in row["progress"]
    # an unmasked model step drops the preview: the scan must not keep saying that nothing was sent
    assert model_step(db, mask_settings, provider_from_settings(mask_settings), sid, "off") == "succeeded"
    row = scan_row(db, sid)
    assert row["masking"] is None and "mask" not in row["progress"]


def test_api_ingest_then_model_step(db: Database, scan_settings: Settings) -> None:
    auth.throttle.reset()
    app = create_app(scan_settings)
    client = WsClient(app, base_url="https://testserver")
    assert client.post("/v1/session", json={"password": PASSWORD}).status_code == 200
    caps = client.get("/v1/overview").json()["capabilities"]
    assert caps["scan_location"] == "local" and caps["masking_available"] is False and caps["masking_on"] is False
    got = client.post("/v1/scans", json={"mode": "ingest"})
    assert got.status_code == 202, got.text
    sid = got.json()["id"]
    sources = configured_sources(scan_settings)
    drain(db, scan_settings, NoModel(), load_packs(scan_settings.normpack_dir), sources)
    status = client.get("/v1/scans/latest").json()
    assert status["state"] == "ingested" and status["mode"] == "ingest" and status["estimate_tokens"] > 0
    assert any(d["duplicate_group"] for d in status["documents"])
    refused = client.post(f"/v1/scans/{sid}/model", json={"masking": "on"})
    assert refused.status_code == 409 and refused.json()["code"] == "masking_unavailable"
    assert client.post(f"/v1/scans/{sid}/model", json={}).status_code == 202
    drain(db, scan_settings, provider_from_settings(scan_settings), load_packs(scan_settings.normpack_dir), sources)
    status = client.get(f"/v1/scans/{sid}").json()
    assert status["state"] == "succeeded" and status["model_requested_by"]
    again = client.post(f"/v1/scans/{sid}/model", json={})
    assert again.status_code == 409 and again.json()["code"] == "not_ingested"
    # a full scan without a body keeps working as before
    assert client.post("/v1/scans").status_code == 202


# --- spend ----------------------------------------------------------------------------------------


def test_prices_tiers_dated_ids_and_unknown_models(scan_settings: Settings) -> None:
    prices = spend.load_prices(scan_settings.prices_file)
    assert prices.cost("claude-sonnet-5-6", 1_000_000, 100_000) == Decimal("3.000000")
    assert prices.cost("claude-haiku-5-5", 100_000, 10_000) == Decimal("0.015000")
    assert prices.cost("claude-haiku-5-5", 100_001, 0) == Decimal("0.050001")  # above the price step
    assert prices.cost("claude-haiku-5-5-20261201", 1_000, 0) == prices.cost("claude-haiku-5-5", 1_000, 0)
    assert prices.cost("some-new-model", 1_000_000, 0) == Decimal("2.000000")  # the most expensive entry
    with pytest.raises(ValueError):
        spend.parse_prices({"models": {"m": [{"up_to": 10, "input": 1, "output": 1}]}})


def month_total(db: Database) -> Decimal:
    return spend.month_spend(db).usd


def test_billed_calls_record_cost_per_call_scan_and_month(db: Database, scan_settings: Settings) -> None:
    provider = Billed(provider_from_settings(scan_settings))
    state, sid = run(db, scan_settings, provider)
    assert state == "succeeded" and provider.calls > 0
    with db.tx(DEMO_WORKSPACE) as tx:
        calls = tx.one(
            "select count(*) filter (where cost_usd > 0) as priced, count(*) filter (where not cached) as made, "
            "sum(cost_usd) as usd from llm_call where scan_id = %(s)s",
            {"s": sid},
        )
    assert calls is not None and calls["priced"] == calls["made"] > 0
    row = scan_row(db, sid)
    assert row["cost_usd"] == calls["usd"] > 0
    assert month_total(db) == row["cost_usd"]
    with db.global_tx() as conn:
        m = conn.execute("select provider, calls from model_spend").fetchall()
    assert m == [{"provider": "anthropic", "calls": calls["made"]}]
    # a rescan of the same documents is answered from the cache: no cost, no new month total
    before = month_total(db)
    state, again = run(db, scan_settings, provider)
    assert state == "succeeded" and scan_row(db, again)["cost_usd"] == 0 and month_total(db) == before
    line = spend.report_line(db, "Lantri", 200, 180)
    assert line.startswith(f"Lantri used USD {before:.2f} of the USD 200 monthly credit in ")
    assert "cap USD 180; 1 scan, " in line


def test_unbilled_providers_cost_nothing(db: Database, scan_settings: Settings) -> None:
    state, sid = run(db, scan_settings, provider_from_settings(scan_settings))
    assert state == "succeeded" and scan_row(db, sid)["cost_usd"] == 0 and month_total(db) == 0


def set_month(db: Database, usd: str) -> None:
    with db.global_tx() as conn:
        conn.execute(
            "insert into model_spend (month, provider, usd, calls) values (%s, 'anthropic', %s, 1) "
            "on conflict (month, provider) do update set usd = excluded.usd",
            [spend.month_start(), Decimal(usd)],
        )


def test_monthly_cap_refuses_new_cloud_scans(db: Database, make_settings: Callable[..., Settings]) -> None:
    cloud = make_settings(**SCAN, llm_provider="anthropic", anthropic_api_key="k" * 20)
    set_month(db, "180")
    sources = configured_sources(cloud)
    audit = seed(db, cloud, sources)
    with pytest.raises(ScanRefused) as exc:
        start_scan(db, DEMO_WORKSPACE, cloud, audit, sources, "test", "anthropic")
    assert exc.value.code == "monthly_budget"
    assert "USD" not in exc.value.detail  # the month's total spans workspaces: no amounts for tenants
    # ingest is always allowed; its model step is refused at the cap
    sid = start_scan(db, DEMO_WORKSPACE, cloud, audit, sources, "test", "anthropic", mode="ingest")
    drain(db, cloud, NoModel(), load_packs(cloud.normpack_dir), sources)
    assert queue.wait_idle(db, DEMO_WORKSPACE, sid, 5) == "ingested"
    with pytest.raises(ScanRefused) as exc:
        request_model_step(db, DEMO_WORKSPACE, cloud, sid, "test", None)
    assert exc.value.code == "monthly_budget"
    set_month(db, "179.99")
    request_model_step(db, DEMO_WORKSPACE, cloud, sid, "test", None)  # below the cap: queued


def test_the_cap_stops_a_running_scan(db: Database, scan_settings: Settings) -> None:
    set_month(db, "179.999")
    provider = Billed(provider_from_settings(scan_settings))
    state, sid = run(db, scan_settings, provider)
    row = scan_row(db, sid)
    assert state == "partial" and "monthly_budget" in row["reason"], row["reason"]
    assert "USD" not in row["reason"]
    assert 1 <= provider.calls <= scan_settings.llm_concurrency  # a call per worker at most past the cap
    assert month_total(db) >= Decimal(180)
