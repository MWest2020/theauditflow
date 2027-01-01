---
status: draft
last_reviewed: 2027-01-01
---

# Model providers: design for a configurable provider

A design note. **Nothing here is built yet.** The note covers four things: how the provider port works today, what any provider
must offer, three ways to add one (AWS Bedrock in an EU region, an OpenAI-compatible endpoint, and the existing Anthropic
API), and how a workspace owner would set one up. The work is split into issues #27 to #31. What is built is described
in the [model provider port](../reference/llm-provider.md). The data rule comes from
[ADR 0003](adr/0003-llm-provider-port-eu-default.md).

Provider facts in this note were read on 2027-01-01 from Anthropic's pages *Claude in Amazon Bedrock* and *Claude on Amazon
Bedrock (bedrock-runtime)* at platform.claude.com. They change often, so check them again before building.

## The port today

- **One call shape.** `LlmProvider.complete(LlmRequest) -> LlmResponse` (`src/theauditflow/llm/port.py`).
  - A request has a role, our system prompt, the document text as the only user content, a closed JSON schema, an answer
    limit and a prompt version. It also has `shared_chars`, the length of the prefix it shares with other requests of the
    scan, and, on a retry, a `correction`.
  - A response has the parsed object, the input and output tokens, the stop reason, the model id and a `Billing` record:
    cache read, cache write, batch or not.
  - A failure has one of five types: `truncated`, `schema`, `usage_limit`, `provider_error`, `timeout`.
- **The provider's own work is small.** Our code does the rest, whatever the provider:
  - the check against the full schema;
  - one retry with the errors of that check;
  - quote verification against the passage that was sent;
  - the masking guard;
  - the answer cache, keyed by provider, model, prompt version, prompt, schema and content;
  - the ledger (`llm_call`, `scan.cost_usd`, `model_spend`);
  - the token budget and the allowance.

  So a new provider only has to turn a request into a call and the answer into a response.
- **Selection is per deployment.**
  - `llm/select.py` is an if-chain over `LLM_PROVIDER`.
  - Model ids per role come from `models/profiles.yaml`, or from `LLM_MODEL_<ROLE>`.
  - `DATA_CLASS` decides which providers may start: `customer` needs `bedrock` in the EU with a model marked as having no
    retention. That provider is not built, so the rule has no implementation.
- **What the `anthropic` provider uses.**
  - Structured output through `output_config.format`. The schema is sent without `maxItems`; our check enforces it.
  - Two prompt-cache breakpoints: after our prompt, and after the shared prefix.
  - 12,000 tokens of thinking headroom.
  - The Message Batches API, for evaluation runs only.

## What a provider must offer

| Need | Level | Why |
|---|---|---|
| JSON answers to a schema (native schema, or JSON mode plus our check) | must | Every role answers in a closed schema. Without native schema support, more answers fail the check and cost a retry |
| Token counts per call | must | Ledger, per-scan budget and allowance |
| Errors that map to the five failure types | must | Partial results, retries and the monthly cap depend on them |
| Processing region and retention known per model | must for customer data | ADR 0003: EU region, no provider-side retention |
| Prompt cache | should | On the demo scan 73 % of the input came from the cache, and the scan cost 29 % less ([prompt cache](../reference/eval-2026-12-30-prompt-cache.md)) |
| Context of at least about 64,000 tokens | should | Selection reads candidates in parts of about 120,000 characters. A smaller context needs smaller parts, which means more calls |
| Batch interface | nice | Halves the cost of evaluation runs. Live scans do not use it |

## Options

### A. Anthropic API (built)

- **Needs:** all of them. Structured output, explicit cache breakpoints, batches.
- **Region:** `us` or `global` inference only (ADR 0003), so synthetic data only. A customer could use it with their own
  key only after accepting a non-EU endpoint explicitly, recorded as an event (ADR 0003, bring your own key).
- **Quality risk:** none beyond what is measured. The evaluations ran on these model ids.
- **Evaluations:** done ([model choice](../reference/model-choice.md), [framework evaluations](../reference/framework-evals.md)).
- **Role:** development, the dev cluster, and evaluation runs in batches.

### B. AWS Bedrock in an EU region (#27)

- **Endpoint.** Bedrock serves Claude through the Messages API on its `bedrock-mantle` endpoint. The request body is the
  same as the Anthropic API's, and structured outputs and prompt caching are supported.
  - The official SDK has a Bedrock client for it, so the provider can reuse `request_params` and `parse_message` from
    `anthropic_api.py`. Only the client and the model ids change.
  - The Message Batches API is not on that endpoint.
- **Region.** The EU inference profile (`eu.` prefix) routes within EU regions, and some regions (for example
  `eu-west-1` and `eu-north-1`) also take in-region calls. Regional and EU endpoints cost 10 % more than global ones.
  The provider refuses `global.` and `us.` ids under `DATA_CLASS=customer`.
- **Models.**
  - Claude Haiku 5.5 has an `eu` profile, and so does Claude Sonnet 5.5.
  - **Claude Sonnet 5.6, the triage model of `economy`, has no `eu` profile** (only `global` and `us`).
  - So the EU route needs a profile of its own, `economy-eu`: Haiku 5.5 for the reading roles and Sonnet 5.5 for triage,
    until Sonnet 5.6 gets an EU profile.
- **Credentials.** The AWS credential chain: an IAM role for the worker, or short-lived credentials. Bedrock also has
  bearer tokens. A long-lived one is a standing secret, so use it only where the host cannot assume a role.
- **Retention.** Bedrock's data handling is AWS's, set out on its data protection page. The claim "no provider-side
  retention" must be cited from that page, with the date it was read, before `LLM_MODEL_NO_RETENTION` is set on any entry.
- **Quality risk: low to medium.**
  - Sonnet 5.5 met every threshold as the model for every role on 22 December
    ([evaluation](../reference/eval-2026-12-22.md)), but on older prompt versions (`triage-3`).
  - `economy-eu` (Haiku reads, Sonnet 5.5 judges) has not been measured on the current prompts.
  - The cache minimum per breakpoint may differ per model and endpoint. That changes cost, not answers.
- **Evaluations:** the demo evaluation and every framework set, two runs each with direct calls, then five runs for the
  run-to-run variance of triage. Each demo-set run costs about as much as a demo scan (USD 0.23 to 0.32 at list price on
  the Anthropic API).
- **Size:** M for the provider (#27), plus the evaluation record (#31).

### C. An OpenAI-compatible endpoint (#30)

There are two kinds:
- **An EU-hosted model.** A provider that runs the model in the EU under an EU contract.
- **A local model.** vLLM or Ollama on the operator's or the customer's own hardware. This fits the self-hosted and
  open-source tiers: no text leaves the customer's network.

What the provider needs, and the risks:
- **Structured output.** Many servers take `response_format` with a JSON schema (vLLM through guided decoding; Ollama
  through `format` with a schema), but support differs per server and model.
  - The provider takes the capability from configuration: `json_schema`, `json_object` or `none`.
  - With `json_object` or `none`, it relies on our schema check and the one retry. Expect more retries.
- **Cache.** No breakpoints. vLLM's automatic prefix caching uses the shared prefix our prompts already put first. On
  hosted endpoints, whether cached input is cheaper differs per provider.
- **Batch.** Usually not available, or not compatible. It is not needed.
- **Context.** Small local models often have 8,000 to 32,000 tokens. Selection's part size must then come from
  configuration (today it is fixed at about 120,000 characters), and more parts means more calls.
- **Thinking.** Depends on the model. No headroom is added; the answer limit is the role's own.
- **Quality risk: high for triage, medium for the reading roles.**
  - Triage is where a smaller model already judged unstably: Haiku met the reading roles but not judging
    ([model choice](../reference/model-choice.md)).
  - For `claims` and `select`, code still rejects every quote that is not in the passage. But recall can drop without any
    error, so it has to be measured: claims recall, and passage recall per step
    ([passage recall](../reference/eval-2026-12-26-passage-recall.md)).
  - Dutch documents are a further risk for small open models.
- **Evaluations:** the full set per role mix. Start with the reading roles on the new provider and triage unchanged. Offer
  triage on it only when its own evaluation passes.
- **Role mix across providers.** The registry could allow a provider per role. That puts two processors in the data path,
  and both must meet the data rule. Leave it out until there is a measured reason.
- **Size:** M for the provider (#30). The evaluations are part of #31.

### Side by side

| | Anthropic API | Bedrock EU | OpenAI-compatible, EU-hosted | OpenAI-compatible, local |
|---|---|---|---|---|
| Customer documents | no (synthetic only; own key after explicit acceptance) | yes, once built and evaluated | yes, if contract and region hold, after evaluation | yes, after evaluation |
| Structured output | native | native | per server | per server |
| Prompt cache | explicit, priced | explicit, priced | varies | automatic prefix, no price effect |
| Batch | yes (evaluation) | not on the Messages endpoint | varies | no |
| Models | as measured | Haiku 5.5, Sonnet 5.5 in the EU; Sonnet 5.6 not | open or vendor models | open models |
| Quality risk | measured | low to medium (triage on Sonnet 5.5) | high for triage | high for triage |
| Built | yes | no (#27) | no (#30) | no (#30) |

## Re-running the evaluations per provider (#31)

- `theauditflow eval --provider <kind> --profile <name>` runs the demo evaluation and every framework set on that provider
  and profile. It prints the cost before it starts, and the monthly cap applies.
- The run writes an evaluation record, `eval/providers/<provider>-<profile>.json`, with:
  - the model ids and prompt versions;
  - the date;
  - pass or fail per set and per threshold;
  - the cost.
- A profile can be chosen for real documents only when its record passes and its prompt versions match `versions.lock`.
  A test fails when an offered profile has no such record.
- Run again when the model id, the provider or a prompt version changes, and at least once a quarter, because a provider
  can change a model behind the same id.

## Setup for the workspace owner (#28, #29)

There are two levels:

- **The operator** decides which providers an instance offers (`LLM_PROVIDERS_ALLOWED`), with the credentials the
  operator holds (Bedrock role, API key). The data-class rule is checked at start, as now.
- **The workspace owner** picks among those, or enters an own key where the instance allows own keys. The choice is
  stored per workspace (#28). The worker builds the provider for each scan from the workspace.

The owner's flow, on one settings page, *Model provider*:

```
1 Provider   ( ) Bedrock, EU (Frankfurt)    no retention · evaluated 2027-01-xx
             ( ) Own key: Anthropic API     outside the EU · needs your acceptance
             ( ) Own endpoint (OpenAI-compatible)   not evaluated: synthetic data only
2 Key        [ write-only field ]  set 2027-01-xx, ends in ...a1b2   (own key only)
3 Profile    economy-eu (default) · quality-eu          region: eu-central-1
4 Test       [ Run test call ]  one synthetic passage, quote checked by code: passed in 2.1 s
5 Confirm    Provider, region, retention, profile, evaluation date.  [ Save ]
```

- Only the owner changes it. Other roles see one line on the scan panel: "Model calls go through Bedrock, eu-central-1."
- Every change is an event in the audit log. So is the acceptance of an endpoint outside the EU.
- A failed test call names its type in plain words (`usage_limit`: "the key has no credit or hit a rate limit") and saves
  nothing.
- The key is never shown again. The API returns only its last four characters and when it was set.
- There is no fallback. If a workspace key fails, the scan ends with that failure. It never falls back to the operator's key.

## Recommended path

1. **Bedrock EU with `economy-eu`** (#27), plus its evaluation record (#31). This is the only route for customer
   documents, and it is what the site and ADR 0003 already promise. Sonnet 5.5 is the triage model until Sonnet 5.6 has an
   EU profile. Switch only after the evaluation has been run again.
2. **The Anthropic API stays** for synthetic data, the dev cluster, and evaluation batches.
3. **The registry, per-workspace settings and the setup page** (#28, #29) come next. They make "Anthropic is one option"
   true for a workspace, and they carry bring your own key.
4. **The OpenAI-compatible provider** (#30) is an experiment for the reading roles. It is offered only on a passing record.

## Sizes

| Issue | What | Size |
|---|---|---|
| #27 | Bedrock provider in an EU region, `economy-eu` profile | M |
| #31 | Evaluation per provider and profile, gating | M |
| #28 | Provider registry and per-workspace model settings | L |
| #29 | Setup flow for the workspace owner | M |
| #30 | OpenAI-compatible provider, experimental | M |

S is under a day, M one to five days, L more.
