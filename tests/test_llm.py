import json
import re
from pathlib import Path

import pytest

from theauditflow.config import ConfigError, Settings
from theauditflow.llm import claude_cli
from theauditflow.llm.claude_cli import ClaudeCliProvider, parse_cli_output
from theauditflow.llm.fake import FakeProvider
from theauditflow.llm.port import LlmError, LlmFailure, LlmRequest, Role

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["state"],
    "properties": {"state": {"type": "string", "enum": ["conform", "minor", "major", "unclear_interview"]}},
}
REQ = LlmRequest(role=Role.TRIAGE, system="sys", user_content="doc text", json_schema=SCHEMA)
OK = {"demo_password": "p" * 12, "session_secret": "s" * 32}


def cli_settings(**kw: object) -> Settings:
    return Settings(**OK, llm_provider="claude_cli", llm_model_triage="model-from-config", **kw)  # type: ignore[arg-type]


def test_claude_cli_refuses_in_image(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(claude_cli.IMAGE_MARKER_ENV, "1")
    with pytest.raises(ConfigError, match="container"):
        ClaudeCliProvider(cli_settings(), binary="/bin/true")


def test_claude_cli_command_disables_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(claude_cli.IMAGE_MARKER_ENV, raising=False)
    monkeypatch.setattr(claude_cli, "in_container_image", lambda: False)
    cmd = ClaudeCliProvider(cli_settings(), binary="/usr/bin/claude").command(REQ)
    assert cmd[:2] == ["/usr/bin/claude", "-p"]
    joined = " ".join(cmd)
    for flag in (
        "--tools",
        "--setting-sources",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--json-schema",
        "--output-format json",
        "--model model-from-config",
    ):
        assert flag in joined
    assert cmd[cmd.index("--tools") + 1] == ""
    assert "doc text" not in joined  # document text goes on stdin, never in arguments


def test_claude_cli_needs_model_id(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(claude_cli, "in_container_image", lambda: False)
    no_profiles = tmp_path / "none.yaml"  # no model file: no role has a model
    s = Settings(**OK, llm_provider="claude_cli", llm_models_file=no_profiles)  # type: ignore[arg-type]
    p = ClaudeCliProvider(s, binary="/bin/true")
    with pytest.raises(ConfigError, match="LLM_MODEL_TRIAGE"):
        p.command(REQ)
    p = ClaudeCliProvider(Settings(**OK, llm_provider="claude_cli"), binary="/bin/true")  # type: ignore[arg-type]
    assert p.command(REQ)[3]  # the default profile names a model for every role


def test_parse_ok() -> None:
    out = json.dumps(
        {
            "structured_output": {"state": "minor"},
            "usage": {"input_tokens": 10, "output_tokens": 3},
            "modelUsage": {"m1": {}},
        }
    )
    res = parse_cli_output(0, out, "", REQ)
    assert res.parsed == {"state": "minor"} and res.input_tokens == 10 and res.model_id == "m1"


@pytest.mark.parametrize(
    ("out", "failure"),
    [
        ({"structured_output": {"state": "not_applicable"}}, LlmFailure.SCHEMA),
        ({"result": "x"}, LlmFailure.SCHEMA),
        ({"is_error": True, "result": "Claude AI usage limit reached"}, LlmFailure.USAGE_LIMIT),
        ({"stop_reason": "max_tokens", "structured_output": {"state": "minor"}}, LlmFailure.TRUNCATED),
    ],
)
def test_parse_failures(out: dict[str, object], failure: LlmFailure) -> None:
    with pytest.raises(LlmError) as e:
        parse_cli_output(0, json.dumps(out), "", REQ)
    assert e.value.failure is failure


def test_fake_provider_scripted_misbehaviour() -> None:
    p = FakeProvider({"triage": {"state": "not_applicable"}})
    with pytest.raises(LlmError) as e:
        p.complete(REQ)
    assert e.value.failure is LlmFailure.SCHEMA
    with pytest.raises(LlmError) as e:
        FakeProvider({"triage": "__truncated__"}).complete(REQ)
    assert e.value.failure is LlmFailure.TRUNCATED
    assert FakeProvider({"triage": {"state": "conform"}}).complete(REQ).parsed == {"state": "conform"}


def test_worker_smoke_with_fake(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    from theauditflow import config
    from theauditflow.worker import main

    monkeypatch.setattr(config, "get_settings", lambda: Settings(**OK))  # type: ignore[arg-type]
    monkeypatch.setattr(main, "get_settings", lambda: Settings(**OK))  # type: ignore[arg-type]
    assert main.run(smoke=True) == 0
    assert "quote verified=True" in capsys.readouterr().out


def test_no_name_or_model_literal_outside_config() -> None:
    import re

    from theauditflow.config import DEFAULT_DISPLAY_NAME, REPO_ROOT

    model_like = re.compile(
        r"""["'](claude-(?:opus|sonnet|haiku)[\w.-]*|anthropic\.[\w.:-]+|gpt-[\w.-]+|gemini-[\w.-]+)["']"""
    )
    paths = [
        *Path(REPO_ROOT / "src").rglob("*.py"),
        *Path(REPO_ROOT / "web/src").glob("*.ts"),
        REPO_ROOT / "web/index.html",
        REPO_ROOT / "openapi/openapi.json",
    ]
    for p in paths:
        text = p.read_text(encoding="utf-8")
        assert not model_like.search(text), f"model id literal in {p}"
        if p.name != "config.py":
            assert DEFAULT_DISPLAY_NAME.lower() not in text.lower(), f"product name in {p}"


# --- anthropic (Messages API) ---------------------------------------------------------------------


class _Block:
    def __init__(self, text: str) -> None:
        self.type, self.text = "text", text


class _Usage:
    input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens = 10, 5, 2, 0


class _Msg:
    def __init__(self, text: str, stop: str = "end_turn") -> None:
        self.content, self.stop_reason, self.model, self.usage = [_Block(text)], stop, "model-x", _Usage()


class _Client:
    def __init__(self, answer: _Msg) -> None:
        self.answer = answer
        self.sent: list[dict[str, object]] = []
        self.messages = self

    def create(self, **kw: object) -> _Msg:
        self.sent.append(kw)
        return self.answer


def api_settings(**kw: object) -> Settings:
    kw = {"anthropic_api_key": "test-key", **kw}
    return Settings(**OK, llm_provider="anthropic", llm_model_triage="model-from-config", **kw)  # type: ignore[arg-type]


def test_anthropic_request_shape_and_parse() -> None:
    from theauditflow.llm.anthropic_api import AnthropicProvider

    client = _Client(_Msg('{"state": "minor"}'))
    res = AnthropicProvider(api_settings(), client=client).complete(REQ)
    assert res.parsed == {"state": "minor"} and res.input_tokens == 12 and res.output_tokens == 5
    sent = client.sent[0]
    assert sent["model"] == "model-from-config" and sent["system"] == [
        {"type": "text", "text": "sys", "cache_control": {"type": "ephemeral"}}
    ]
    assert sent["max_tokens"] == REQ.max_output_tokens + 12_000  # room for thinking, which counts against it
    assert sent["messages"] == [{"role": "user", "content": "doc text"}]  # document text only in the user turn
    assert sent["output_config"] == {"format": {"type": "json_schema", "schema": SCHEMA}}


def test_anthropic_schema_drops_unsupported_array_sizes() -> None:
    from theauditflow.llm.anthropic_api import api_schema
    from theauditflow.prompts import SCHEMAS

    for schema in SCHEMAS.values():
        text = json.dumps(api_schema(schema))
        assert '"maxItems"' not in text
        assert all(int(n) <= 1 for n in re.findall(r'"minItems": (\d+)', text))


@pytest.mark.parametrize(
    ("msg", "failure"),
    [
        (_Msg('{"state": "minor"}', stop="max_tokens"), LlmFailure.TRUNCATED),
        (_Msg('{"state": "maybe"}'), LlmFailure.SCHEMA),
        (_Msg("not json"), LlmFailure.SCHEMA),
        (_Msg("", stop="refusal"), LlmFailure.PROVIDER_ERROR),
    ],
)
def test_anthropic_failures(msg: _Msg, failure: LlmFailure) -> None:
    from theauditflow.llm.anthropic_api import AnthropicProvider

    with pytest.raises(LlmError) as e:
        AnthropicProvider(api_settings(), client=_Client(msg)).complete(REQ)
    assert e.value.failure is failure


def test_anthropic_needs_key_and_synthetic_data(monkeypatch: pytest.MonkeyPatch) -> None:
    from theauditflow.llm.anthropic_api import AnthropicProvider

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY is not set"):  # the API process starts without it
        AnthropicProvider(api_settings(anthropic_api_key=None))
    with pytest.raises(ConfigError, match="requires DATA_CLASS=synthetic"):
        api_settings(data_class="customer")
    p = AnthropicProvider(api_settings())  # a real client from the key; nothing is sent
    assert p.name == "anthropic"


def test_anthropic_sends_the_correction_after_our_prompt() -> None:
    from dataclasses import replace

    from theauditflow.llm.anthropic_api import AnthropicProvider

    client = _Client(_Msg('{"state": "minor"}'))
    AnthropicProvider(api_settings(), client=client).complete(replace(REQ, correction="fix $.state"))
    sent = client.sent[0]
    assert sent["system"] == [  # after the cache breakpoint, so the retry still reads our prompt from the cache
        {"type": "text", "text": "sys", "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": "\n\nfix $.state"},
    ]
    assert "".join(b["text"] for b in sent["system"]) == replace(REQ, correction="fix $.state").system_prompt  # type: ignore[attr-defined]
    assert sent["messages"] == [{"role": "user", "content": "doc text"}]  # the user turn is unchanged


def test_schema_failures_carry_every_error() -> None:
    from theauditflow.llm.anthropic_api import AnthropicProvider

    with pytest.raises(LlmError) as e:
        AnthropicProvider(api_settings(), client=_Client(_Msg('{"state": "maybe"}'))).complete(REQ)
    assert e.value.extra["schema_errors"] == [
        "$.state: not one of the allowed values ['conform', 'minor', 'major', 'unclear_interview']"
    ]
