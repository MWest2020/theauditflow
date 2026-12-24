import pytest

from theauditflow.config import ConfigError, Settings

OK = {"demo_password": "p" * 12, "session_secret": "s" * 32}


def test_missing_password_refuses_start() -> None:
    with pytest.raises(ConfigError, match="DEMO_PASSWORD"):
        Settings(session_secret="s" * 32)


@pytest.mark.parametrize("provider", ["anthropic", "claude_cli"])
def test_direct_providers_need_synthetic(provider: str) -> None:
    with pytest.raises(ConfigError, match="synthetic"):
        Settings(**OK, llm_provider=provider, data_class="customer")


def test_customer_needs_bedrock_in_eu_without_retention() -> None:
    with pytest.raises(ConfigError, match="EU"):
        Settings(**OK, llm_provider="bedrock", data_class="customer", llm_region="us-east-1")
    with pytest.raises(ConfigError, match="retention"):
        Settings(**OK, llm_provider="bedrock", data_class="customer", llm_region="eu-central-1")


def test_sample_mode_is_never_customer_data() -> None:
    with pytest.raises(ConfigError, match="sample"):
        Settings(
            **OK, llm_provider="bedrock", data_class="customer", llm_region="eu-central-1", llm_model_no_retention=True
        )


def test_display_name_is_configurable() -> None:
    assert Settings(**OK, display_name="Other").display_name == "Other"


ROLES = ("claims", "summarize", "compare", "select", "triage", "prepare")


def test_the_default_profile_reads_with_the_small_model_and_judges_with_the_larger() -> None:
    import yaml

    from theauditflow.config import REPO_ROOT

    raw = yaml.safe_load((REPO_ROOT / "models/profiles.yaml").read_text(encoding="utf-8"))
    s = Settings(**OK, llm_provider="claude_cli")
    got = {r: s.model_for(r) for r in ROLES}
    assert got == raw["profiles"][raw["default"]] and all(got.values())
    assert got["triage"] != got["claims"]  # judging is not done by the reading model


def test_a_role_from_the_environment_wins_and_an_unknown_profile_stops_the_start() -> None:
    s = Settings(**OK, llm_provider="claude_cli", llm_model_profile="quality", llm_model_claims="my-model")
    assert s.model_for("claims") == "my-model" and s.model_for("triage") == s.model_for("compare")
    assert Settings(**OK).model_for("triage") is None  # the fake provider needs no model
    with pytest.raises(ConfigError, match="LLM_MODEL_PROFILE"):
        Settings(**OK, llm_provider="claude_cli", llm_model_profile="nope")
