"""The Message Batches API behind the provider port, for evaluation runs: half the price of direct calls, and
an answer within the hour rather than in seconds (at most 24 hours). Never used for a live scan.

The pipeline keeps asking one request at a time per thread. Requests that arrive close together (a step of
the scan starts all of its calls at once) are sent as one batch, and each thread waits for its own answer.
A scan is therefore about six batches after each other: claims, summaries, comparisons, selection, triage
and preparation, plus one per round of retries."""

from __future__ import annotations

import sys
import threading
import time
import uuid
from concurrent.futures import Future
from typing import Any

import anthropic

from theauditflow.config import Settings
from theauditflow.llm.anthropic_api import AnthropicProvider, api_failure, parse_message, request_params
from theauditflow.llm.port import LlmError, LlmFailure, LlmRequest, LlmResponse

Waiting = tuple[dict[str, Any], "Future[Any]"]
READ_ATTEMPTS = 5


class AnthropicBatchProvider:
    name = "anthropic"  # the same models and answers: stored answers and the ledger stay one provider's
    batch = True
    # Requests in one batch at most: each waiting thread may open a database connection when the answers
    # come in, so this stays well under PostgreSQL's 100. It also keeps a batch far under its size limit.
    workers = 32

    def __init__(self, settings: Settings, client: Any = None, quiet_s: float = 3.0, poll_s: float = 20.0) -> None:
        self.settings = settings
        self.client = AnthropicProvider(settings, client).client
        self.quiet_s, self.poll_s = quiet_s, poll_s
        self.lock = threading.Lock()
        self.waiting: list[Waiting] = []
        self.timer: threading.Timer | None = None

    def complete(self, req: LlmRequest) -> LlmResponse:
        params = request_params(req, self.settings)
        answer: Future[Any] = Future()
        with self.lock:
            self.waiting.append((params, answer))
            if self.timer is not None:
                self.timer.cancel()
            # sent when no request has come in for `quiet_s`
            self.timer = threading.Timer(self.quiet_s, self._send)
            self.timer.daemon = True
            self.timer.start()
        return parse_message(answer.result(), req, batch=True)

    def _send(self) -> None:
        with self.lock:
            batch, self.waiting = self.waiting, []
        if not batch:
            return
        by_id = {uuid.uuid4().hex: w for w in batch}
        try:
            self._run(by_id)
        except anthropic.APIError as exc:
            self._fail(by_id, api_failure(exc))
        except Exception as exc:  # a waiting thread must always get an answer
            self._fail(by_id, LlmError(LlmFailure.PROVIDER_ERROR, f"batch: {type(exc).__name__}"))

    def _run(self, by_id: dict[str, Waiting]) -> None:
        batches = self.client.messages.batches
        sent = batches.create(requests=[{"custom_id": k, "params": params} for k, (params, _) in by_id.items()])
        print(f"batch: {sent.id}, {len(by_id)} requests", file=sys.stderr, flush=True)
        status = sent.processing_status
        while status != "ended":  # the API ends every batch within 24 hours
            time.sleep(self.poll_s)
            try:
                status = batches.retrieve(sent.id).processing_status
            except anthropic.APIError as exc:
                if not _passing(exc):
                    raise
        for attempt in range(1, READ_ATTEMPTS + 1):
            try:
                for r in batches.results(sent.id):  # in any order
                    answer = by_id[r.custom_id][1]
                    if not answer.done():
                        _settle(answer, r.result)
                break
            except anthropic.APIError as exc:
                if attempt == READ_ATTEMPTS or not _passing(exc):
                    raise
                time.sleep(self.poll_s)
        self._fail(by_id, LlmError(LlmFailure.PROVIDER_ERROR, "the batch has no result for this request"))

    @staticmethod
    def _fail(by_id: dict[str, Waiting], error: LlmError) -> None:
        for _, answer in by_id.values():
            if not answer.done():  # one error object per thread: a raised exception carries its traceback
                answer.set_exception(LlmError(error.failure, error.detail))


def _passing(exc: anthropic.APIError) -> bool:
    """The batch is already paid for: a lost connection, a rate limit or a server error is waited out."""
    return not isinstance(exc, anthropic.APIStatusError) or exc.status_code == 429 or exc.status_code >= 500


def _settle(answer: Future[Any], result: Any) -> None:
    if result.type == "succeeded":
        answer.set_result(result.message)
    elif result.type == "errored":
        err = result.error.error
        answer.set_exception(LlmError(LlmFailure.PROVIDER_ERROR, f"batch: {err.type}: {str(err.message)[:200]}"))
    else:  # expired or canceled: not billed
        answer.set_exception(LlmError(LlmFailure.PROVIDER_ERROR, f"batch: request {result.type}"))
