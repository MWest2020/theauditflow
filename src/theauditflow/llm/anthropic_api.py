"""Anthropic API provider (add-demo task 6.1): the Messages API with JSON outputs, through the official SDK.

For scans on synthetic data only: it refuses to start unless DATA_CLASS=synthetic and an API key is set
(`ANTHROPIC_API_KEY`). The key is read from the configuration, never logged or stored. Document text goes
in the user message, our prompt in `system`, the closed schema in `output_config.format`.

The API's JSON outputs accept a subset of JSON Schema: array sizes other than `minItems` 0 or 1 return an
error, and string lengths are accepted but not enforced. The schema sent is therefore our schema without
`maxItems` (and with `minItems` capped at 1); the answer is checked against the full schema by
`schema_errors`, as for every provider, and a too-long list or string is a `schema` failure.

The models think by default (adaptive thinking), and thinking counts against `max_tokens`: Haiku 5.5 used
all of a 1,500-token limit on thinking in the round trip of 29 December. Each call therefore gets
`THINKING_HEADROOM` tokens on top of the role's answer limit; only the tokens used are paid for.

Prompt caching: a breakpoint after our system prompt, and one after the part of the user message that other
requests of the scan share (`LlmRequest.shared_chars`). The API writes a cache entry only at a breakpoint
and ignores one on a prefix under the model's minimum (512 tokens on the models of our profiles). Entries
live five minutes from their last use, which a running scan keeps up.
"""

from __future__ import annotations

import json
from typing import Any

import anthropic

from theauditflow.config import ConfigError, DataClass, Settings
from theauditflow.llm.port import Billing, LlmError, LlmFailure, LlmRequest, LlmResponse, schema_failure
from theauditflow.llm.schema import schema_errors

THINKING_HEADROOM = 12_000


def api_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Our closed schema in the form the API's JSON outputs accept."""
    out: dict[str, Any] = {}
    for k, v in schema.items():
        if k == "maxItems":
            continue
        if k == "minItems":
            out[k] = min(int(v), 1)
        elif k == "properties" and isinstance(v, dict):
            out[k] = {name: api_schema(sub) for name, sub in v.items()}
        elif k == "items" and isinstance(v, dict):
            out[k] = api_schema(v)
        else:
            out[k] = v
    return out


CACHE = {"type": "ephemeral"}


def request_params(req: LlmRequest, settings: Settings) -> dict[str, Any]:
    """The Messages API request, the same for a direct call and for one request of a batch."""
    model = settings.model_for(req.role)
    if not model:
        raise ConfigError(f"no model id configured for role {req.role} (LLM_MODEL_{req.role.upper()})")
    system: list[dict[str, Any]] = [{"type": "text", "text": req.system, "cache_control": CACHE}]
    if req.correction:  # after the breakpoint, so a retry still reads our prompt from the cache
        system.append({"type": "text", "text": req.system_prompt[len(req.system) :]})  # its blank line included
    content: str | list[dict[str, Any]] = req.user_content
    if 0 < req.shared_chars < len(req.user_content):
        content = [
            {"type": "text", "text": req.user_content[: req.shared_chars], "cache_control": CACHE},
            {"type": "text", "text": req.user_content[req.shared_chars :]},
        ]
    return {
        "model": model,
        "max_tokens": req.max_output_tokens + THINKING_HEADROOM,
        "system": system,
        "messages": [{"role": "user", "content": content}],
        "output_config": {"format": {"type": "json_schema", "schema": api_schema(req.json_schema)}},
    }


def api_failure(exc: anthropic.APIError) -> LlmError:
    if isinstance(exc, anthropic.APITimeoutError):
        return LlmError(LlmFailure.TIMEOUT, "no answer in time")
    if isinstance(exc, anthropic.RateLimitError):
        return LlmError(LlmFailure.USAGE_LIMIT, "rate or spend limit reached")
    if isinstance(exc, anthropic.APIStatusError):
        return LlmError(LlmFailure.PROVIDER_ERROR, f"HTTP {exc.status_code}: {str(exc.message)[:200]}")
    return LlmError(LlmFailure.PROVIDER_ERROR, f"connection: {type(exc).__name__}")


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, settings: Settings, client: Any = None, timeout_s: float = 300.0) -> None:
        if settings.data_class is not DataClass.SYNTHETIC:
            raise ConfigError("anthropic requires DATA_CLASS=synthetic")
        if client is None:
            if settings.anthropic_api_key is None:
                raise ConfigError("anthropic: ANTHROPIC_API_KEY is not set")
            client = anthropic.Anthropic(
                api_key=settings.anthropic_api_key.get_secret_value(), timeout=timeout_s, max_retries=2
            )
        self.client, self.settings = client, settings

    def complete(self, req: LlmRequest) -> LlmResponse:
        params = request_params(req, self.settings)
        try:
            msg = self.client.messages.create(**params)
        except anthropic.APIError as exc:
            raise api_failure(exc) from exc
        return parse_message(msg, req)


def billing_of(usage: Any, batch: bool) -> Billing:
    """`cache_creation` splits the writes by lifetime; without it they are five-minute writes."""
    written = int(getattr(usage, "cache_creation_input_tokens", 0) or 0)
    hour = int(getattr(getattr(usage, "cache_creation", None), "ephemeral_1h_input_tokens", 0) or 0)
    return Billing(int(getattr(usage, "cache_read_input_tokens", 0) or 0), written - hour, hour, batch)


def parse_message(msg: Any, req: LlmRequest, batch: bool = False) -> LlmResponse:
    usage = msg.usage
    bill = billing_of(usage, batch)
    # `usage.input_tokens` is only what follows the last breakpoint
    tin = int(usage.input_tokens or 0) + bill.cache_read + bill.cache_write + bill.cache_write_1h
    tout = int(usage.output_tokens or 0)
    stop = str(msg.stop_reason or "")
    if stop == "max_tokens":
        raise LlmError(LlmFailure.TRUNCATED, stop, tin, tout, billing=bill)
    if stop == "refusal":
        raise LlmError(LlmFailure.PROVIDER_ERROR, "the model refused the request", tin, tout, billing=bill)
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LlmError(LlmFailure.SCHEMA, "the answer is not JSON", tin, tout, billing=bill) from exc
    if not isinstance(parsed, dict):
        raise LlmError(LlmFailure.SCHEMA, "the answer is not an object", tin, tout, billing=bill)
    errs = schema_errors(parsed, req.json_schema)
    if errs:
        raise schema_failure(errs, tin, tout, bill)
    return LlmResponse(parsed, tin, tout, stop, str(msg.model), bill)
