---
status: current
last_reviewed: 2027-01-01
---

# Models and tokens

Which model providers exist, where the provider and the models are configured, which model does which
role, what counts as a token, where to see the spend, and what a scan costs. The internals are on the
[model provider page](llm-provider.md); the prices per offer in the [cost model](pricing-cost-model.md).

## In short

- The **ingest** is code: reading, extraction, duplicates, the masking preview and the estimate call no
  model and use **0 tokens**.
- Tokens are used only in the **model step**, by six roles: `claims`, `summarize`, `compare`, `select`,
  `triage`, `prepare` ([how it works](../explanation/how-lantri-works.md#3-landscape-triage-and-preparation-the-model-step)).
- One demo scan with a real model: about **440,000 tokens, USD 0.22 to 0.23** at list price with the
  prompt cache; a rescan of unchanged documents: 0 tokens.
- The provider is chosen **per deployment** by the operator, not per organisation and not on a screen.

## Providers: what exists today

Every model call goes through one port with one protocol ([ADR 0003](../explanation/adr/0003-llm-provider-port-eu-default.md)).
The design is provider-agnostic; today's real providers are not: both call Anthropic's models.

| `LLM_PROVIDER` | State | What it is | Used for |
|---|---|---|---|
| `fake` | built, the default | No model. Replays the hand-written sample answers of the synthetic set; everything else runs for real | Tests, CI, local runs, demos without a model |
| `claude_cli` | built | The `claude -p` command under the operator's own login, on the operator's machine; refuses to run inside the container image | The operator's development and evaluations, synthetic data only |
| `anthropic` | built (29 December 2026) | The Anthropic Messages API with an API key (`ANTHROPIC_API_KEY`), with prompt cache; batches for evaluations | The dev preview since 30 December 2026, synthetic data only |
| `bedrock` | **not built** ([#27](https://github.com/MWest2020/theauditflow/issues/27)) | A cloud provider's EU region without provider-side retention | Required before any customer document (`DATA_CLASS=customer` accepts nothing else) |

So the Anthropic API is optional in the sense that the product runs end to end without any model
(`fake`), and an ingest never needs one. A real analysis today needs `anthropic` or `claude_cli`.

**Planned, not built.** The design is in [model providers](../explanation/model-providers.md); this
page describes only what runs today.

- `bedrock` in an EU region, for customer data [#27](https://github.com/MWest2020/theauditflow/issues/27). Sonnet 5.6 has no EU profile there yet, so the
  design adds an `economy-eu` profile (Sonnet 5.5 judges); it is not measured on the current prompts.
- An OpenAI-compatible endpoint for EU-hosted or local models, experimental [#30](https://github.com/MWest2020/theauditflow/issues/30). No local model
  provider exists today.
- A provider registry with settings per organisation [#28](https://github.com/MWest2020/theauditflow/issues/28) and a setup page for the owner [#29](https://github.com/MWest2020/theauditflow/issues/29);
  today there is no setting per organisation and none on a screen.
- Every provider and profile evaluated before it may be chosen [#31](https://github.com/MWest2020/theauditflow/issues/31).
- The organisation's own key: a design note in the
  [cost model](pricing-cost-model.md#bring-your-own-key-design-note-not-built). The plans `own_key` and
  `open_source` exist only as token budgets.

## Where it is configured

All of it is environment configuration of the worker (the process that runs scans), checked at start;
a missing or contradictory value stops the process ([configuration](configuration.md#model-provider)).

| Variable | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `fake` | `fake`, `claude_cli`, `anthropic`; `bedrock` is refused as not built |
| `ANTHROPIC_API_KEY` | none | The key for `anthropic`, worker only, never logged |
| `LLM_MODEL_PROFILE` | `economy` | Which model per role, from `models/profiles.yaml` |
| `LLM_MODEL_CLAIMS` ... `LLM_MODEL_PREPARE` | from the profile | Override the model of one role |
| `LLM_MODELS_FILE` | `models/profiles.yaml` | The profiles; model ids live there and in the environment, never in code |
| `DATA_CLASS` | `synthetic` | `synthetic` allows `claude_cli` and `anthropic`; `customer` requires `bedrock` in an EU region with no retention (`LLM_REGION`, `LLM_MODEL_NO_RETENTION`) |
| `LLM_MONTHLY_BUDGET_USD` | `180` | Monthly cap on billed model cost for the whole instance |
| `TOKEN_BUDGET`, `PLAN_TOKEN_BUDGETS` | 3 million for `trial` | Tokens per scan per plan ([token budget per plan](configuration.md#token-budget-per-plan)) |

On the dev preview these values sit in the homelab repository (`cluster-config/infra/lantri/api.yaml`:
`LLM_PROVIDER: "anthropic"`, the cap); the key is a Kubernetes Secret mounted in the worker only.
Switching back to no model is `LLM_PROVIDER: "fake"` there. The scan panel names the provider in use.

## Which model does what

| Role | What it does | `economy` (default) | `quality` |
|---|---|---|---|
| `claims` | Reads each document once; what it says, with a literal quote | Haiku 5.5 | Sonnet 5.6 |
| `summarize` | Summarises each topic | Haiku 5.5 | Sonnet 5.6 |
| `compare` | Finds contradictions within a topic | Haiku 5.5 | Sonnet 5.6 |
| `select` | Keeps at most 24 of the candidate passages per requirement | Haiku 5.5 | not used |
| `triage` | Judges each requirement | Sonnet 5.6 | Sonnet 5.6 |
| `prepare` | Writes actions and interview questions | Haiku 5.5 | Sonnet 5.6 |

Why this mix: [model choice](model-choice.md). A profile is offered only after it met every threshold of
the evaluation.

## What counts as a token

A token counts when a model call is made: its **input plus its output**, thinking included, for the six
roles above.

| Counts | Does not count |
|---|---|
| Every call of the six roles | The ingest: listing, extraction, duplicates, masking preview, estimate |
| Input read from the provider's prompt cache, at its full count (it costs 5 to 10 % of the price, but it is a token) | Candidate search, quote checks, rules, priority and readiness: code |
| A retried attempt after an answer failed the schema check | Answers reused from our own answer cache, such as unchanged documents on a rescan |

Three meters read those tokens:

| Meter | Scope | Over it |
|---|---|---|
| Token budget per scan | One scan, from the organisation's plan | Before the first call: the scan fails `over_budget`; during: the rest is "not assessed" and the scan ends partial |
| Token allowance | An offer's tokens across scans, granted by the operator (`theauditflow allowance`) | Starting a scan is refused |
| Monthly cap in USD | The whole instance, billed providers only | Full scans and model steps are refused; ingests still run |

All tokens weigh the same in the budget and the allowance, whichever model used them, although a
Sonnet token costs twenty times a Haiku token at list price. For an offer used mostly on triage that
gap can cost more than the price; weighting tokens per model, and not charging our own failed
attempts, is planned [#49](https://github.com/MWest2020/theauditflow/issues/49).

## Where to see the spend

| Where | What | Who |
|---|---|---|
| Scan panel on the Dashboard | Per scan: model calls, answered from earlier scans, tokens of the budget, failed attempts, "USD x at list price" | Everyone in the organisation |
| `GET {ws}/scans/{scan_id}` ([API](api.md)) | The same, with `cost_usd` | API clients |
| `theauditflow spend [--scans] [--month YYYY-MM]` | The month's billed cost against the credit and cap; `--scans` lists each scan's cost and cache share | Operator |
| `theauditflow allowance <workspace id>` | Tokens left per grant | Operator |
| The provider's console | The real bill | Operator |

In the dev cluster:

```
kubectl -n lantri exec deploy/lantri-worker -- python -m theauditflow.cli spend --scans
```

The ledger prices every call at list price from `models/prices.yaml` and errs high; `fake` and
`claude_cli` cost nothing in it. There is no spend view for the user yet [#48](https://github.com/MWest2020/theauditflow/issues/48).

## What a scan costs

Measured, one demo scan in the dev cluster on 31 December 2026: 15 documents read, 27 requirements,
profile `economy`, masking on, prompt cache, 126 calls, 192 seconds
([report](eval-2026-12-31-cost-250.md), numbers in `eval/prompt-cache/2026-12-31-on-1.json`):

| Role | Tokens (in + out) | Share of tokens | USD | Share of cost |
|---|---|---|---|---|
| claims | 50,353 | 11 % | 0.011 | 5 % |
| summarize | 30,613 | 7 % | 0.006 | 3 % |
| compare | 38,807 | 9 % | 0.004 | 2 % |
| select | 212,027 | 48 % | 0.007 | 3 % |
| triage | 75,039 | 17 % | 0.198 | 86 % |
| prepare | 31,486 | 7 % | 0.004 | 2 % |
| **scan** | **438,325** | | **0.231** | |

The scan of 30 December cost USD 0.22; without the prompt cache the same scan costs about USD 0.31
([prompt cache](eval-2026-12-30-prompt-cache.md)). Masking adds about 4 % tokens and 5 % cost
([five runs each](eval-2026-12-30-masking-5plus5.md)).

**Estimated, not measured**: 250 documents against both full starter packs (176 requirements now; estimated at 173), about
35 million tokens and USD 12.3 (10.6 to 15.2) ([estimate](eval-2026-12-31-cost-250.md)). At that size
selection takes most of the tokens and triage most of the cost. The [cost model](pricing-cost-model.md), which the
price page follows, computes 36.4 million for 176 requirements.
