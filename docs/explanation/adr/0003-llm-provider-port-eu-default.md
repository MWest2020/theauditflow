---
status: draft
last_reviewed: 2026-12-21
---

# 0003: One LLM provider port; platform default runs inside the EU

Decision status: proposed.

## Context

NFO-006 requires that processing stays in the EU. FO-022 asks for customer-supplied keys. Facts
checked against the providers' official documentation in December 2026; re-check before production:

- The Anthropic API offers inference geography `us` or `global` and workspace geography `us`. It
  cannot keep processing in the EU.
- Amazon Bedrock offers Claude models in EU regions, through an EU inference profile and in some
  regions singly, at a premium over global endpoints.
- A Bedrock EU endpoint does not offer the message batch interface, the files interface or
  server-side fallback.
- The provider's most capable model tier requires provider-side retention and is not available under
  zero data retention.

## Decision

- All model calls go through one small port. Implementations: Bedrock (EU region), Anthropic API,
  Claude Code on the operator's machine, and a deterministic fake for tests.
- Claude Code (`claude -p`) runs under the operator's own subscription and only for the operator's own
  development and evaluation. The provider's terms (read 2026-12-21) do not permit routing other
  people's requests through a subscription, or storing its login. Scans started by others use an API
  key or Bedrock.
- Configuration carries a data class. `customer` requires Bedrock in an EU region and a model entry
  marked as having no provider-side retention; anything else stops the process at start.
  `synthetic` may use the Anthropic API or Claude Code.
- A model tier that requires provider-side retention never processes customer documents. The rule is
  enforced on the model entry in configuration, not by convention.
- Model ids exist only in configuration. A check fails the build on a model id in code.
- BYOK (later phase): a key for an endpoint outside the EU takes document text outside the EU. The
  workspace shows this, and an admin must accept it explicitly before the key is used; the acceptance
  is an event.

## Rejected

- **Anthropic API as platform default.** Fails NFO-006.
- **Provider SDK calls spread through the code.** Every provider change becomes a search.
- **A general multi-provider framework.** More surface than a port with three implementations.
- **Self-hosted open models as default.** Possible behind the same port; quality on this task is
  unmeasured and it needs GPU hosting. Not excluded, not planned.

## Consequences

- No batch discount and no provider-side fallback: the worker does its own concurrency, backoff and
  partial results. The EU premium and the missing batch interface are cost drivers.
- Results differ per model, so a change of model id invalidates the committed evaluation report.
- These provider facts age. The date above is part of the decision.
