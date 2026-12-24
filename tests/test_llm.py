import json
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
