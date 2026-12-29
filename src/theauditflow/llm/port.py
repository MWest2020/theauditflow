"""LLM provider port (ADR 0003). Every model call goes through `LlmProvider.complete`.

Implementations: `fake` (deterministic, tests and CI), `claude_cli` (Claude Code under the operator's
own login, synthetic data, operator's machine only), `anthropic` (the Messages API with a key, synthetic
data only) and `bedrock` (to come, task 6.2).
Another vendor is one more implementation of this protocol and must pass the same evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol


class Role(StrEnum):
    CLAIMS = "claims"
    SUMMARIZE = "summarize"
    COMPARE = "compare"
    TRIAGE = "triage"
    PREPARE = "prepare"
    SELECT = "select"  # picks the passages triage needs from many candidates (a cheap model reads them)


@dataclass(frozen=True)
class LlmRequest:
    role: Role
    system: str
    # Untrusted document text goes here, never in `system`.
    user_content: str
    json_schema: dict[str, Any]
    max_output_tokens: int = 4000
    prompt_version: str = ""
    # What the request is about, in structured form (document, topic, requirement, passage and claim ids).
    # Never sent to a real provider; used by the fake provider and for the call record.
    meta: dict[str, Any] = field(default_factory=dict, compare=False)


@dataclass(frozen=True)
class LlmResponse:
    parsed: dict[str, Any]
    input_tokens: int
    output_tokens: int
    stop_reason: str
    model_id: str


class LlmFailure(StrEnum):
    TRUNCATED = "truncated"
    SCHEMA = "schema"
    USAGE_LIMIT = "usage_limit"
    PROVIDER_ERROR = "provider_error"
    TIMEOUT = "timeout"


@dataclass
class LlmError(Exception):
    failure: LlmFailure
    detail: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return f"{self.failure}: {self.detail}"


class MaskingRefused(Exception):
    """The provider-port guard found a value the mask should have replaced (ADR 0014). Not an `LlmError`,
    so no fallback catches it: the item the call served becomes `not_assessed: masking_refused`."""

    def __init__(self, hits: list[tuple[str, str]]) -> None:
        super().__init__("; ".join(sorted({f"{layer}:{kind}" for layer, kind in hits})))
        self.hits = hits


class LlmProvider(Protocol):
    name: str

    def complete(self, req: LlmRequest) -> LlmResponse: ...
