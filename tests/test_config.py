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
