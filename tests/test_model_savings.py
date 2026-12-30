"""Prompt caching, batches for evaluation runs, and their prices in the ledger (openspec/changes/add-model-savings)."""

from __future__ import annotations

import json
import threading
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from types import SimpleNamespace as NS
from typing import Any

import anthropic
import httpx
import pytest

from tests.test_ingest_and_spend import SCAN, run, scan_row, scan_settings, set_month  # noqa: F401
from tests.test_llm import REQ, api_settings
from theauditflow import spend
from theauditflow.config import ConfigError, Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.llm.anthropic_api import AnthropicProvider, request_params
from theauditflow.llm.anthropic_batch import AnthropicBatchProvider
from theauditflow.llm.port import Billing, LlmError, LlmFailure, LlmProvider, LlmRequest, LlmResponse, Role
from theauditflow.llm.select import provider_from_settings
from theauditflow.packs.loader import load_packs
from theauditflow.store import DEMO_WORKSPACE, seed, start_scan
from theauditflow.worker import queue
from theauditflow.worker.main import drain

SONNET, HAIKU = "claude-sonnet-5-6", "claude-haiku-5-5"
MARK = {"type": "ephemeral"}


def message(text: str = '{"state": "minor"}', read: int = 0, written: int = 0, hour: int = 0) -> Any:
    usage = NS(
        input_tokens=100,
        output_tokens=50,
        cache_read_input_tokens=read,
        cache_creation_input_tokens=written,
        cache_creation=NS(ephemeral_5m_input_tokens=written - hour, ephemeral_1h_input_tokens=hour),
    )
    return NS(content=[NS(type="text", text=text)], stop_reason="end_turn", model="model-x", usage=usage)


# --- prices ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("model", "billing", "usd"),
    [
        # 1,000,000 prompt tokens in all and 100,000 out, Sonnet: 2 in, 10 out, 0.10 read, 2.50 and 4 written
        (SONNET, Billing(), "3"),
        (SONNET, Billing(cache_read=900_000), "1.29"),
        (SONNET, Billing(cache_write=900_000), "3.45"),
        (SONNET, Billing(cache_write_1h=900_000), "4.8"),
        (SONNET, Billing(cache_read=500_000, cache_write=300_000, cache_write_1h=100_000), "2.4"),
        (SONNET, Billing(batch=True), "1.5"),
        (SONNET, Billing(cache_read=900_000, batch=True), "0.645"),
        # Haiku above its step at 100,000 prompt tokens: 0.50 in, 2.50 out, 0.05 read
        (HAIKU, Billing(cache_read=900_000), "0.345"),
    ],
)
def test_the_price_of_cached_and_batched_calls(
    scan_settings: Settings,  # noqa: F811
    model: str,
    billing: Billing,
    usd: str,
) -> None:
    prices = spend.load_prices(scan_settings.prices_file)
    assert prices.cost(model, 1_000_000, 100_000, billing) == Decimal(usd)


def test_the_price_step_counts_cached_tokens(scan_settings: Settings) -> None:  # noqa: F811
    prices = spend.load_prices(scan_settings.prices_file)
    assert prices.cost(HAIKU, 100_000, 0, Billing(cache_read=100_000)) == Decimal("0.001")
    assert prices.cost(HAIKU, 100_001, 0, Billing(cache_read=100_001)) == Decimal("0.005")


# --- the request and its usage --------------------------------------------------------------------


def test_the_shared_part_ends_at_a_breakpoint_and_the_text_is_unchanged() -> None:
    req = replace(REQ, user_content="the documents|the requirement", shared_chars=14)
    content = request_params(req, api_settings())["messages"][0]["content"]
    assert content == [
        {"type": "text", "text": "the documents|", "cache_control": MARK},
        {"type": "text", "text": "the requirement"},
    ]
    whole = replace(req, shared_chars=len(req.user_content))
    assert request_params(whole, api_settings())["messages"][0]["content"] == req.user_content  # no empty block


def test_usage_splits_reads_and_writes() -> None:
    client = NS(messages=NS(create=lambda **kw: message(read=700, written=200, hour=50)))
    res = AnthropicProvider(api_settings(), client=client).complete(REQ)
    assert res.input_tokens == 1000  # the whole prompt: 100 + 700 + 200
    assert res.billing == Billing(cache_read=700, cache_write=150, cache_write_1h=50)
    client = NS(messages=NS(create=lambda **kw: message("not json", read=700)))
    with pytest.raises(LlmError) as e:
        AnthropicProvider(api_settings(), client=client).complete(REQ)
    assert e.value.input_tokens == 800 and e.value.billing.cache_read == 700  # a failed answer is paid for too


class Marked:
    """A billed provider that reports what a prompt cache would do with the marked prefixes (4 characters a
    token): a prefix seen before is read, a new one is written."""

    name = "anthropic"

    def __init__(self, inner: LlmProvider, batch: bool = False) -> None:
        self.inner, self.batch = inner, batch
        self.sent: list[LlmRequest] = []
        self.seen: set[tuple[str, str]] = set()
        self.lock = threading.Lock()

    def complete(self, req: LlmRequest) -> LlmResponse:
        res = self.inner.complete(req)
        prefix = (str(req.role), req.user_content[: req.shared_chars])
        with self.lock:
            self.sent.append(req)
            hit = prefix in self.seen
            self.seen.add(prefix)
        n = req.shared_chars // 4
        return replace(res, model_id=SONNET, billing=Billing(n if hit else 0, 0 if hit else n, 0, self.batch))


def test_a_scan_shares_its_documents_between_selections(db: Database, scan_settings: Settings) -> None:  # noqa: F811
    settings = scan_settings.model_copy(update={"llm_model_select": HAIKU})  # a billed provider selects with a model
    provider = Marked(provider_from_settings(settings))
    state, sid = run(db, settings, provider)
    assert state == "succeeded"
    by_role: dict[str, list[LlmRequest]] = {}
    for r in provider.sent:
        by_role.setdefault(str(r.role), []).append(r)
    for role in ("select", "claims"):
        reqs = by_role[role]
        assert len(reqs) > 5 and len({r.user_content[: r.shared_chars] for r in reqs}) == 1 and reqs[0].shared_chars
        assert len({r.user_content for r in reqs}) == len(reqs)  # what differs comes after the shared part
    first = by_role["select"][0]
    assert first.user_content[: first.shared_chars].startswith("<document ")
    assert first.user_content[first.shared_chars :].startswith("Requirement: ")
    assert not any(r.shared_chars for role, rs in by_role.items() if role not in ("select", "claims") for r in rs)
    # the ledger holds the parts and prices each call by them
    with db.tx(DEMO_WORKSPACE) as tx:
        calls = tx.all("select * from llm_call where scan_id = %(s)s and not cached", {"s": sid})
    prices = spend.load_prices(scan_settings.prices_file)
    for c in calls:
        b = Billing(c["cache_read_tokens"], c["cache_write_tokens"])
        assert c["cost_usd"] == prices.cost(SONNET, c["input_tokens"], c["output_tokens"], b)
    assert sum(c["cache_read_tokens"] for c in calls) > sum(c["cache_write_tokens"] for c in calls) > 0
    assert scan_row(db, sid)["cost_usd"] == sum(c["cost_usd"] for c in calls) == spend.month_spend(db).usd
    share = spend.scans_this_month(db)[0]["cache_read_share"]
    assert 0 < share < 1


def test_candidates_cut_per_requirement_are_not_marked(db: Database, make_settings: Callable[..., Settings]) -> None:
    settings = make_settings(**SCAN, database_url=db.url, triage_max_passages=30, llm_model_select=HAIKU)
    provider = Marked(provider_from_settings(settings))
    state, _ = run(db, settings, provider)
    selects = [r for r in provider.sent if r.role is Role.SELECT]
    assert state == "succeeded" and selects and not any(r.shared_chars for r in selects)


# --- batches --------------------------------------------------------------------------------------


class Batches:
    """The Message Batches endpoints: a batch ends on its second look, its results come in reverse order."""

    def __init__(self, outcome: Callable[[dict[str, Any]], Any]) -> None:
        self.outcome = outcome
        self.made: list[list[dict[str, Any]]] = []
        self.looks: dict[str, int] = {}
        self.drops = 0  # looks that fail with a lost connection
        self.messages = NS(batches=self)

    def create(self, requests: list[dict[str, Any]]) -> Any:
        self.made.append(requests)
        return NS(id=f"b{len(self.made) - 1}", processing_status="in_progress")

    def retrieve(self, bid: str) -> Any:
        if self.drops:
            self.drops -= 1
            raise anthropic.APIConnectionError(request=httpx.Request("GET", "https://example.test"))
        self.looks[bid] = self.looks.get(bid, 0) + 1
        return NS(processing_status="ended" if self.looks[bid] > 1 else "in_progress")

    def results(self, bid: str) -> Any:
        for r in reversed(self.made[int(bid[1:])]):
            result = self.outcome(r["params"])
            if result is not None:
                yield NS(custom_id=r["custom_id"], result=result)


def batch_provider(client: Batches) -> AnthropicBatchProvider:
    return AnthropicBatchProvider(api_settings(), client=client, quiet_s=0.2, poll_s=0.01)


def echo(params: dict[str, Any]) -> Any:
    n = int(params["messages"][0]["content"])
    text = json.dumps({"state": ["conform", "minor", "major"][n % 3]})
    return NS(type="succeeded", message=message(text, read=n))


def test_calls_made_together_are_one_batch_and_each_gets_its_own_answer() -> None:
    client = Batches(echo)
    client.drops = 2
    provider = batch_provider(client)
    reqs = [replace(REQ, user_content=str(n)) for n in range(12)]
    with ThreadPoolExecutor(12) as pool:
        out = list(pool.map(provider.complete, reqs))
    assert len(client.made) == 1 and len({r["custom_id"] for r in client.made[0]}) == 12
    assert [r.parsed["state"] for r in out] == [["conform", "minor", "major"][n % 3] for n in range(12)]
    assert [r.billing for r in out] == [Billing(cache_read=n, batch=True) for n in range(12)]
    assert client.made[0][0]["params"] in [request_params(r, api_settings()) for r in reqs]


@pytest.mark.parametrize(
    ("result", "failure", "detail"),
    [
        (NS(type="expired"), LlmFailure.PROVIDER_ERROR, "expired"),
        (
            NS(type="errored", error=NS(error=NS(type="invalid_request_error", message="bad"))),
            LlmFailure.PROVIDER_ERROR,
            "invalid_request_error",
        ),
        (None, LlmFailure.PROVIDER_ERROR, "no result"),
        (NS(type="succeeded", message=message('{"state": "maybe"}')), LlmFailure.SCHEMA, "$.state"),
    ],
)
def test_a_request_without_a_usable_answer_fails_alone(result: Any, failure: LlmFailure, detail: str) -> None:
    client = Batches(lambda p: result if p["messages"][0]["content"] == "1" else echo(p))
    provider = batch_provider(client)
    with ThreadPoolExecutor(2) as pool:
        good, bad = (pool.submit(provider.complete, replace(REQ, user_content=c)) for c in "01")
        assert good.result(10).parsed == {"state": "conform"}
        with pytest.raises(LlmError, match=detail.replace("$", r"\$")) as e:
            bad.result(10)
    assert e.value.failure is failure and e.value.billing.batch is (failure is LlmFailure.SCHEMA)


def test_batches_need_the_api_provider(scan_settings: Settings) -> None:  # noqa: F811
    with pytest.raises(ConfigError, match="LLM_PROVIDER=anthropic"):
        provider_from_settings(scan_settings, batch=True)


def start(db: Database, settings: Settings, batch: bool) -> uuid.UUID:
    sources = configured_sources(settings)
    return start_scan(db, DEMO_WORKSPACE, settings, seed(db, settings, sources), sources, "test", "fake", batch=batch)


def test_batch_jobs_go_to_the_evaluation_only(db: Database, scan_settings: Settings) -> None:  # noqa: F811
    sid = start(db, scan_settings, batch=True)
    packs, sources = load_packs(scan_settings.normpack_dir), configured_sources(scan_settings)
    provider = Marked(provider_from_settings(scan_settings), batch=True)
    assert drain(db, scan_settings, provider, packs, sources) == 0  # the deployment's worker leaves them
    assert drain(db, scan_settings, provider, packs, sources, batch=True) == len(sources) + 1
    assert queue.wait_idle(db, DEMO_WORKSPACE, sid, 5) == "succeeded"
    with db.tx(DEMO_WORKSPACE) as tx:
        calls = tx.all("select batch, cost_usd from llm_call where scan_id = %(s)s", {"s": sid})
    assert calls and all(c["batch"] and c["cost_usd"] > 0 for c in calls)
    start(db, scan_settings, batch=False)
    assert queue.claim(db, "eval", batch=True) is None  # and the evaluation leaves live scans


def test_an_abandoned_batch_job_is_finished_by_any_worker(db: Database, scan_settings: Settings) -> None:  # noqa: F811
    start(db, scan_settings, batch=True)
    job = queue.claim(db, "eval", batch=True)
    assert job is not None
    with db.global_tx() as conn:
        conn.execute("update job set lease_until = now() - interval '2 minutes' where id = %s", [job["id"]])
    assert queue.claim(db, "live") is None
    with db.global_tx() as conn:
        conn.execute("update job set lease_until = now() - interval '16 minutes' where id = %s", [job["id"]])
    again = queue.claim(db, "live")
    assert again is not None and again["id"] == job["id"]


class Held(Marked):
    """Holds every call until no more come in, as a batch does."""

    workers = 32

    def __init__(self, inner: LlmProvider) -> None:
        super().__init__(inner, batch=True)
        self.in_flight = self.most = 0

    def complete(self, req: LlmRequest) -> LlmResponse:
        with self.lock:
            self.in_flight += 1
            self.most = max(self.most, self.in_flight)
        threading.Event().wait(0.3)
        try:
            return super().complete(req)
        finally:
            with self.lock:
                self.in_flight -= 1


def test_a_batch_cannot_run_past_the_monthly_cap(db: Database, scan_settings: Settings) -> None:  # noqa: F811
    set_month(db, "179.96")
    settings = scan_settings.model_copy(update=dict.fromkeys(["llm_model_claims", "llm_model_triage"], SONNET))
    provider = Held(provider_from_settings(settings))
    state, sid = run(db, settings, provider)
    assert state == "partial" and "monthly_budget" in scan_row(db, sid)["reason"]
    # about USD 0.01 is held per call, so far fewer than the 14 documents are in flight together
    assert 1 <= provider.most <= 5 and spend.month_spend(db).usd < Decimal("180.02")
