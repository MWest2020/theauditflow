"""Claude Code (`claude -p`) provider: the operator's own login, on the operator's machine.

For the operator's own development and evaluation on synthetic data only; never to serve other
people (the subscription's terms). It refuses to start inside the container image or unless
DATA_CLASS=synthetic, runs without tools, MCP servers, settings files or stored sessions, passes
document text on standard input, and never reads, copies or stores the login.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from theauditflow.config import ConfigError, DataClass, Settings
from theauditflow.llm.port import LlmError, LlmFailure, LlmRequest, LlmResponse
from theauditflow.llm.schema import schema_errors

IMAGE_MARKER_ENV = "THEAUDITFLOW_IMAGE"  # set in the Dockerfile


def in_container_image() -> bool:
    return os.environ.get(IMAGE_MARKER_ENV) == "1" or Path("/.dockerenv").exists()


class ClaudeCliProvider:
    name = "claude_cli"

    def __init__(self, settings: Settings, binary: str | None = None, timeout_s: int = 300) -> None:
        if in_container_image():
            raise ConfigError("claude_cli runs only on the operator's machine, never in the container image")
        if settings.data_class is not DataClass.SYNTHETIC:
            raise ConfigError("claude_cli requires DATA_CLASS=synthetic")
        found = binary or shutil.which("claude")
        if not found:
            raise ConfigError("claude_cli: the `claude` command is not installed for this user")
        self.binary, self.settings, self.timeout_s = found, settings, timeout_s

    def command(self, req: LlmRequest) -> list[str]:
        model = self.settings.model_for(req.role)
        if not model:
            raise ConfigError(f"no model id configured for role {req.role} (LLM_MODEL_{req.role.upper()})")
        return [
            self.binary,
            "-p",
            "--model",
            model,
            "--tools",
            "",
            "--setting-sources",
            "",
            "--strict-mcp-config",
            "--no-session-persistence",
            "--system-prompt",
            req.system,
            "--output-format",
            "json",
            "--json-schema",
            json.dumps(req.json_schema),
        ]

    def complete(self, req: LlmRequest) -> LlmResponse:
        cmd = self.command(req)
        try:
            proc = subprocess.run(  # noqa: S603 - fixed binary, list form, no shell
                cmd,
                input=req.user_content,
                capture_output=True,
                text=True,
                timeout=self.timeout_s,
                check=False,
                env=_child_env(),
            )
        except subprocess.TimeoutExpired as exc:
            raise LlmError(LlmFailure.TIMEOUT, f"no answer within {self.timeout_s}s") from exc
        return parse_cli_output(proc.returncode, proc.stdout, proc.stderr, req)


def _child_env() -> dict[str, str]:
    # Pass only what the CLI needs to find the operator's own login; no API keys from our config.
    keep = ("HOME", "PATH", "USER", "LANG", "TERM", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME")
    return {k: v for k, v in os.environ.items() if k in keep}


def parse_cli_output(code: int, stdout: str, stderr: str, req: LlmRequest) -> LlmResponse:
    try:
        out: dict[str, Any] = json.loads(stdout) if stdout.strip() else {}
    except json.JSONDecodeError:
        out = {}
    text = f"{out.get('result', '')} {stderr}".lower()
    if "usage limit" in text or "limit reached" in text or "rate limit" in text:
        raise LlmError(LlmFailure.USAGE_LIMIT, "Claude Code usage limit reached")
    usage = out.get("usage") or {}
    tin = (
        int(usage.get("input_tokens", 0))
        + int(usage.get("cache_read_input_tokens", 0))
        + int(usage.get("cache_creation_input_tokens", 0))
    )
    tout = int(usage.get("output_tokens", 0))
    if code != 0 or out.get("is_error"):
        raise LlmError(LlmFailure.PROVIDER_ERROR, f"exit {code}: {stderr.strip()[:200]}", tin, tout)
    stop = str(out.get("stop_reason") or out.get("subtype") or "")
    if stop in ("max_tokens", "error_max_turns"):
        raise LlmError(LlmFailure.TRUNCATED, stop, tin, tout)
    parsed = out.get("structured_output")
    if not isinstance(parsed, dict):
        raise LlmError(LlmFailure.SCHEMA, "no structured_output in the answer", tin, tout)
    errs = schema_errors(parsed, req.json_schema)
    if errs:
        raise LlmError(LlmFailure.SCHEMA, "; ".join(errs[:3]), tin, tout)
    model_ids = list((out.get("modelUsage") or {}).keys())
    return LlmResponse(
        parsed=parsed,
        input_tokens=tin,
        output_tokens=tout,
        stop_reason=stop or "end_turn",
        model_id=model_ids[0] if model_ids else str(req.role),
    )
