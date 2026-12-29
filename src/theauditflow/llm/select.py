"""Choose the provider from configuration. Start-up rules live in `config.startup_problems`."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from theauditflow.config import ConfigError, LlmProviderKind, Settings
from theauditflow.llm.port import LlmProvider


def provider_from_settings(settings: Settings, fake_script: Mapping[str, Any] | None = None) -> LlmProvider:
    kind = settings.llm_provider
    if kind is LlmProviderKind.FAKE:
        if fake_script is not None:
            from theauditflow.llm.fake import FakeProvider

            return FakeProvider(fake_script)
        from theauditflow.llm.gold import GoldProvider

        return GoldProvider(settings.sample_dir)
    if kind is LlmProviderKind.CLAUDE_CLI:
        from theauditflow.llm.claude_cli import ClaudeCliProvider

        return ClaudeCliProvider(settings)
    if kind is LlmProviderKind.ANTHROPIC:
        from theauditflow.llm.anthropic_api import AnthropicProvider

        return AnthropicProvider(settings)
    raise ConfigError(f"LLM_PROVIDER={kind} is not built yet (add-demo task 6.2)")
