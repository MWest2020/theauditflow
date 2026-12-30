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
    # On the one retry after a schema-failing answer: our own note listing the schema check's errors
    # (paths and limits, never the model's or a document's text). Providers send it after `system`.
    correction: str = ""
    # How many leading characters of `user_content` other requests of the scan start with too (0: none). A
    # provider with prompt caching puts a breakpoint there; the text that is sent stays the same.
    shared_chars: int = field(default=0, compare=False)

    @property
    def system_prompt(self) -> str:
        """The system prompt as sent: ours, plus the correction on a retry."""
        return f"{self.system}\n\n{self.correction}" if self.correction else self.system


@dataclass(frozen=True)
class Billing:
    """How a call's input was billed: the parts of `input_tokens` read from and written to the provider's
    prompt cache (5-minute and 1-hour entries have their own price), and whether it ran in a batch."""

    cache_read: int = 0
    cache_write: int = 0
    cache_write_1h: int = 0
    batch: bool = False


PLAIN = Billing()


@dataclass(frozen=True)
class LlmResponse:
    parsed: dict[str, Any]
    input_tokens: int  # all of the prompt, cache reads and writes included
    output_tokens: int
    stop_reason: str
    model_id: str
    billing: Billing = PLAIN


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
    billing: Billing = PLAIN

    def __str__(self) -> str:
        return f"{self.failure}: {self.detail}"


def schema_failure(
    errors: list[str], input_tokens: int = 0, output_tokens: int = 0, billing: Billing = PLAIN
) -> LlmError:
    """A `schema` failure that carries every error of the check, for the retry's correction."""
    return LlmError(
        LlmFailure.SCHEMA, "; ".join(errors[:3]), input_tokens, output_tokens, {"schema_errors": errors}, billing
    )


MAX_CORRECTION_ERRORS = 12


def correction_note(exc: LlmError) -> str:
    """Our note for the one retry after a schema-failing answer: the check's own errors, one per line."""
    errors = list(exc.extra.get("schema_errors") or ([exc.detail] if exc.detail else []))
    if not errors:
        return ""
    shown = errors[:MAX_CORRECTION_ERRORS]
    more = len(errors) - len(shown)
    lines = "\n".join(f"- {e}" for e in shown) + (f"\n- and {more} more" if more > 0 else "")
    return (
        "Your previous answer to this request failed the schema check with these errors:\n"
        f"{lines}\n"
        "Answer the same request again, in full, so that every field meets the schema: shorten text "
        "that is too long, keep lists within their size, and use only the allowed values."
    )


class MaskingRefused(Exception):
    """The provider-port guard found a value the mask should have replaced (ADR 0014). Not an `LlmError`,
    so no fallback catches it: the item the call served becomes `not_assessed: masking_refused`."""

    def __init__(self, hits: list[tuple[str, str]]) -> None:
        super().__init__("; ".join(sorted({f"{layer}:{kind}" for layer, kind in hits})))
        self.hits = hits


class LlmProvider(Protocol):
    name: str

    def complete(self, req: LlmRequest) -> LlmResponse: ...
