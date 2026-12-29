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
"""

from __future__ import annotations

import json
from typing import Any

import anthropic

from theauditflow.config import ConfigError, DataClass, Settings
from theauditflow.llm.port import LlmError, LlmFailure, LlmRequest, LlmResponse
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
        model = self.settings.model_for(req.role)
        if not model:
            raise ConfigError(f"no model id configured for role {req.role} (LLM_MODEL_{req.role.upper()})")
        try:
            msg = self.client.messages.create(
                model=model,
                max_tokens=req.max_output_tokens + THINKING_HEADROOM,
                system=req.system,
                messages=[{"role": "user", "content": req.user_content}],
                output_config={"format": {"type": "json_schema", "schema": api_schema(req.json_schema)}},
            )
        except anthropic.APITimeoutError as exc:
            raise LlmError(LlmFailure.TIMEOUT, "no answer in time") from exc
        except anthropic.RateLimitError as exc:
            raise LlmError(LlmFailure.USAGE_LIMIT, "rate or spend limit reached") from exc
        except anthropic.APIStatusError as exc:
            raise LlmError(LlmFailure.PROVIDER_ERROR, f"HTTP {exc.status_code}: {str(exc.message)[:200]}") from exc
        except anthropic.APIConnectionError as exc:
            raise LlmError(LlmFailure.PROVIDER_ERROR, f"connection: {type(exc).__name__}") from exc
        return parse_message(msg, req)


def parse_message(msg: Any, req: LlmRequest) -> LlmResponse:
    usage = msg.usage
    tin = (
        int(usage.input_tokens or 0)
        + int(getattr(usage, "cache_read_input_tokens", 0) or 0)
        + int(getattr(usage, "cache_creation_input_tokens", 0) or 0)
    )
    tout = int(usage.output_tokens or 0)
    stop = str(msg.stop_reason or "")
    if stop == "max_tokens":
        raise LlmError(LlmFailure.TRUNCATED, stop, tin, tout)
    if stop == "refusal":
        raise LlmError(LlmFailure.PROVIDER_ERROR, "the model refused the request", tin, tout)
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise LlmError(LlmFailure.SCHEMA, "the answer is not JSON", tin, tout) from exc
    if not isinstance(parsed, dict):
        raise LlmError(LlmFailure.SCHEMA, "the answer is not an object", tin, tout)
    errs = schema_errors(parsed, req.json_schema)
    if errs:
        raise LlmError(LlmFailure.SCHEMA, "; ".join(errs[:3]), tin, tout)
    return LlmResponse(parsed=parsed, input_tokens=tin, output_tokens=tout, stop_reason=stop, model_id=str(msg.model))
