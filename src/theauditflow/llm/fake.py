"""Deterministic fake provider: answers from a script keyed by role and a hash of the request."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from theauditflow.llm.port import LlmError, LlmFailure, LlmRequest, LlmResponse
from theauditflow.llm.schema import schema_errors


def request_key(req: LlmRequest) -> str:
    h = hashlib.sha256(json.dumps([req.role, req.system, req.user_content], ensure_ascii=False).encode())
    return f"{req.role}:{h.hexdigest()[:16]}"


class FakeProvider:
    name = "fake"

    def __init__(self, script: Mapping[str, Any], default: Mapping[str, Any] | None = None) -> None:
        self.script, self.default = script, default
        self.calls: list[LlmRequest] = []

    def complete(self, req: LlmRequest) -> LlmResponse:
        self.calls.append(req)
        answer = self.script.get(request_key(req), self.script.get(str(req.role), self.default))
        if answer is None:
            raise LlmError(LlmFailure.PROVIDER_ERROR, f"no scripted answer for {request_key(req)}")
        if answer == "__truncated__":
            raise LlmError(LlmFailure.TRUNCATED, "scripted truncation")
        parsed = dict(answer)
        errs = schema_errors(parsed, req.json_schema)
        if errs:
            raise LlmError(LlmFailure.SCHEMA, "; ".join(errs[:3]))
        return LlmResponse(
            parsed=parsed,
            input_tokens=len(req.user_content) // 4,
            output_tokens=50,
            stop_reason="end_turn",
            model_id="fake",
        )
