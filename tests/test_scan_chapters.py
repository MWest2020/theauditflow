"""Findings per chapter during a scan (change add-findings-per-chapter): stored and served as soon as a
chapter is triaged, provisional until the scan ends, never in the overview before that; and the same in
a real browser on the built page. A gate holds the fake provider's triage answers, so "during the scan"
is a fixed moment and not a matter of timing."""

from __future__ import annotations

import contextlib
import socket
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import uvicorn
from fastapi.testclient import TestClient

from tests.conftest import PASSWORD, WsClient
from tests.test_scan import FILES, SAMPLE, run_scan
from theauditflow.analysis import pipeline as pl
from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.llm.port import LlmRequest, LlmResponse, Role
from theauditflow.llm.select import provider_from_settings
from theauditflow.packs.loader import load_packs
from theauditflow.store import DEMO_WORKSPACE, seed, start_scan
from theauditflow.worker import queue
from theauditflow.worker.main import drain
from theauditflow.worker.scan import scope_items

# In the order the database keeps the scope (jsonb: the shorter key first), which is the order of a scan.
SCOPE = {std["pack"]: list(std["requirements"]) for std in sorted(SAMPLE["standards"], key=lambda x: len(x["pack"]))}
FIRST = {"iso9001-2015:4.3"}  # the first chapter in the demo scope has one requirement
NEXT = {"iso9001-2015:5.2", "iso9001-2015:6.2"}  # and so have the second and the third


class GatedProvider:
    """The gold fake; a triage call waits until its requirement is released."""

    name = "fake"

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self.open = threading.Condition()
        self.released: set[str] = set()
        self.everything = False
        self.broken = False

    def release(self, keys: set[str] | None = None) -> None:
        with self.open:
            self.released |= keys or set()
            self.everything = self.everything or keys is None
            self.open.notify_all()

    def complete(self, req: LlmRequest) -> LlmResponse:
        if req.role is Role.TRIAGE:
            key = req.meta["requirement"]
            with self.open:
                assert self.open.wait_for(lambda: self.everything or key in self.released, 20), f"{key} never released"
            if self.broken:
                raise RuntimeError("the worker lost its database")
        return self.inner.complete(req)


@pytest.fixture
def scan_settings(make_settings: Callable[..., Settings], db: Database) -> Settings:
    return make_settings(
        data_mode="scan",
        database_url=db.url,
        folder_source_enabled=True,
        folder_source_path=f"{FILES / 'nextcloud'},{FILES / 'drive'}",
    )


@contextlib.contextmanager
def gated_scan(db: Database, settings: Settings) -> Iterator[tuple[str, GatedProvider, threading.Thread]]:
    """A scan running in a worker thread, its triage answers held back."""
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    provider = GatedProvider(provider_from_settings(settings))
    # Its own cache salt: answers of an earlier scan would pass the gate.
    scan_id = start_scan(db, DEMO_WORKSPACE, settings, audit, sources, "test", "fake", cache_salt="gated")
    packs = load_packs(settings.normpack_dir)
    worker = threading.Thread(target=drain, args=(db, settings, provider, packs, sources), daemon=True)
    worker.start()
    try:
        yield str(scan_id), provider, worker
    finally:
        provider.release()
        worker.join(60)


def sign_in(settings: Settings) -> WsClient:
    auth.throttle.reset()
    client = WsClient(create_app(settings), base_url="https://testserver")
    assert client.post("/v1/session", json={"password": PASSWORD}).status_code == 200
    return client


def until(check: Callable[[], bool], what: str, seconds: float = 20) -> None:
    end = time.monotonic() + seconds
    while not check():
        assert time.monotonic() < end, f"timed out waiting for: {what}"
        time.sleep(0.1)


def chapters_ready(c: TestClient, scan_id: str) -> int:
    return int(c.get(f"/v1/scans/{scan_id}").json()["chapters_ready"])


def triaged(c: TestClient, scan_id: str) -> int:
    steps = {s["step"]: s["done"] for s in c.get(f"/v1/scans/{scan_id}").json()["steps"]}
    return int(steps.get("triage", 0))


def test_chapters_group_a_scope_by_standard_and_theme(settings: Settings) -> None:
    scope = scope_items(load_packs(settings.normpack_dir), SCOPE)
    got = pl.chapters(scope)
    assert [i.key for c in got for i in c.items] == [i.key for i in scope]  # the demo scope is in chapter order
    assert {i.key for i in got[0].items} == FIRST
    assert len({(c.pack_id, c.name) for c in got}) == len(got) == 13
    assert all(i.pack_id == c.pack_id and i.req.theme == c.name for c in got for i in c.items)
    # The same chapter name in two standards is two chapters; a chapter cut in two is put back together.
    mixed = pl.chapters([scope[0], scope[-1], *scope[1:-1]])
    assert sorted(i.key for c in mixed for i in c.items) == sorted(i.key for i in scope)
    assert len(mixed) == len(got)
    assert pl.chapters([]) == []


def test_a_chapter_is_served_while_the_scan_runs(db: Database, scan_settings: Settings) -> None:
    c = sign_in(scan_settings)
    before = c.get("/v1/overview").json()
    with gated_scan(db, scan_settings) as (scan_id, provider, worker):
        until(lambda: c.get(f"/v1/scans/{scan_id}").json()["chapters_total"] == 13, "the triage step")
        got = c.get(f"/v1/scans/{scan_id}/chapters").json()
        assert got["provisional"] is True and got["state"] == "running"
        assert not any(ch["ready"] or ch["findings"] for ch in got["chapters"])

        provider.release(FIRST)
        until(lambda: chapters_ready(c, scan_id) == 1, "the first chapter")
        got = c.get(f"/v1/scans/{scan_id}/chapters").json()
        assert got["provisional"] is True and got["state"] == "running"
        assert [ch["ready"] for ch in got["chapters"]] == [True] + [False] * 12
        assert not any(ch["findings"] for ch in got["chapters"][1:])
        first = got["chapters"][0]
        assert {f["key"] for f in first["findings"]} == FIRST and first["requirements"] == 1
        assert first["findings"][0]["label"] and first["findings"][0]["quotes"]

        # Of the fourth chapter's two requirements one is done: a chapter is not shown in part.
        provider.release(NEXT | {"iso9001-2015:7.2"})
        until(lambda: triaged(c, scan_id) == 4, "7.2")
        assert chapters_ready(c, scan_id) == 3

        # Readiness and every other number wait for the end.
        during = c.get("/v1/overview").json()
        for part in ("scan", "dashboard", "glance", "triage", "preparation"):
            assert during[part] == before[part], part

        provider.release()
        worker.join(60)
    assert queue.wait_idle(db, DEMO_WORKSPACE, uuid.UUID(scan_id), 5) == "succeeded"
    done = c.get(f"/v1/scans/{scan_id}/chapters").json()
    assert done["provisional"] is False and all(ch["ready"] for ch in done["chapters"])
    assert done["chapters"][0] == first  # what was shown is what the scan ends with
    final = {r["key"]: r for r in c.get("/v1/overview").json()["triage"]["requirements"]}
    shown = {f["key"]: f for ch in done["chapters"] for f in ch["findings"]}
    assert shown.keys() == final.keys()
    for key, f in shown.items():
        r = final[key]
        assert (f["state"], f["basis"], f["rationale"]) == (r["proposed_state"], r["basis"], r["rationale"])
        assert f["quotes"] == r["quotes"], key  # the overview verifies its quotes against the document again


def test_a_retried_scan_starts_its_chapters_again(db: Database, scan_settings: Settings) -> None:
    c = sign_in(scan_settings)
    with gated_scan(db, scan_settings) as (scan_id, provider, worker):
        provider.release(FIRST)
        until(lambda: chapters_ready(c, scan_id) == 1, "the first chapter")
        provider.broken = True  # the job fails after one stored chapter
        provider.release()
        worker.join(60)
        status = c.get(f"/v1/scans/{scan_id}").json()
        assert status["state"] == "running"  # waiting for its next attempt
        with db.global_tx() as conn:
            conn.execute("update job set run_after = now() where state = 'queued'")
        provider.broken = False
        drain(db, scan_settings, provider, load_packs(scan_settings.normpack_dir), configured_sources(scan_settings))
    assert queue.wait_idle(db, DEMO_WORKSPACE, uuid.UUID(scan_id), 5) == "succeeded"
    assert chapters_ready(c, scan_id) == 13


def test_a_failed_scan_stays_provisional(db: Database, scan_settings: Settings) -> None:
    c = sign_in(scan_settings)
    assert run_scan(db, scan_settings) == "succeeded"
    sid = c.get("/v1/scans/latest").json()["id"]
    with db.tx(DEMO_WORKSPACE) as tx:
        tx.execute("update scan set state = 'failed' where workspace_id = %(ws)s and id = %(id)s", {"id": sid})
    assert c.get(f"/v1/scans/{sid}/chapters").json()["provisional"] is True


def test_a_budget_stop_still_stores_every_chapter(
    db: Database, scan_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = pl.triage_requirement

    def stops(call: Any, item: pl.ScopeItem, *args: Any) -> pl.Proposal:
        if item.key not in FIRST:
            raise pl.BudgetExhausted("used up")
        return real(call, item, *args)

    monkeypatch.setattr(pl, "triage_requirement", stops)
    c = sign_in(scan_settings)
    assert run_scan(db, scan_settings) == "partial"
    got = c.get(f"/v1/scans/{c.get('/v1/scans/latest').json()['id']}/chapters").json()
    assert got["provisional"] is False and all(ch["ready"] for ch in got["chapters"])
    reasons = {f["key"]: f["reason_code"] for ch in got["chapters"] for f in ch["findings"]}
    assert {k for k, r in reasons.items() if r != "budget_exhausted"} == FIRST


def test_chapters_of_an_unknown_scan_or_another_workspace(roles: dict[str, WsClient]) -> None:
    for role in ("owner", "viewer"):
        assert roles[role].get(f"/v1/scans/{uuid.uuid4()}/chapters").status_code == 404
        assert roles[role].get("/v1/scans/nonsense/chapters").status_code == 404


# --- in the browser -------------------------------------------------------------------------------


@pytest.fixture
def site(make_settings: Callable[..., Settings], db: Database) -> Iterator[tuple[str, Settings]]:
    """The API with the built page on a local port, as a browser reaches it."""
    if not (Path(__file__).resolve().parents[1] / "web/dist/index.html").is_file():
        pytest.fail("web/dist is not built: run `npm run build` in web/")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://localhost:{port}"
    settings = make_settings(
        data_mode="scan",
        database_url=db.url,
        base_url=url,
        cookie_secure=False,
        folder_source_enabled=True,
        folder_source_path=f"{FILES / 'nextcloud'},{FILES / 'drive'}",
    )
    auth.throttle.reset()
    server = uvicorn.Server(uvicorn.Config(create_app(settings), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    until(lambda: server.started, "the API")
    yield url, settings
    server.should_exit = True
    thread.join(10)


def test_the_scan_view_shows_a_chapter_during_the_scan(site: tuple[str, Settings], db: Database) -> None:
    from playwright.sync_api import expect, sync_playwright

    url, settings = site
    assert run_scan(db, settings) == "succeeded"  # an earlier scan: its figures must stay until the new one ends
    with sync_playwright() as p, p.chromium.launch() as browser:
        page = browser.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        page.locator("input[type=password]").fill(PASSWORD)
        page.keyboard.press("Enter")
        expect(page.locator("h1")).to_be_visible()
        with gated_scan(db, settings) as (_scan_id, provider, worker):
            page.goto(f"{url}/#/dashboard")
            page.reload()
            standing = page.locator(".standing")
            figures = standing.inner_text()
            box = page.locator(".scan-chapters")
            expect(box).to_contain_text("Provisional", timeout=20_000)
            expect(box.locator('.chapter[data-ready="true"]')).to_have_count(0)
            expect(box.locator('.chapter[data-ready="false"]')).to_have_count(13)

            provider.release(FIRST)
            ready = box.locator('.chapter[data-ready="true"]')
            expect(ready).to_have_count(1, timeout=15_000)
            expect(page.locator("#live")).to_contain_text("1 of 13 chapters")
            ready.locator("summary").click()
            finding = box.locator('[data-finding="iso9001-2015:4.3"]')
            expect(finding.locator(".badge")).to_be_visible()
            expect(finding.locator("blockquote").first).to_be_visible()
            expect(page.locator("#scan-note")).to_contain_text("last finished scan")
            assert standing.inner_text() == figures

            # The next chapter arrives; the open one stays open and keeps the focus.
            provider.release(NEXT)
            expect(ready).to_have_count(3, timeout=15_000)
            expect(finding.locator("blockquote").first).to_be_visible()
            assert page.evaluate("document.activeElement.dataset.focus").startswith("chapter:iso9001-2015:")

            page.goto(f"{url}/#/overview")
            expect(page.locator("#scan-note")).to_contain_text("3 of 13 chapters")
            page.goto(f"{url}/#/dashboard")

            provider.release()
            worker.join(60)
            expect(page.locator('[data-scan-state="succeeded"]')).to_be_visible(timeout=15_000)
            expect(box).to_have_count(0)
            expect(page.locator("#scan-note")).to_be_hidden()
        assert errors == []
