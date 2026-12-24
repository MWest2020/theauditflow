---
status: draft
last_reviewed: 2026-12-24
---

# Cost per scan and the pricing model

What one scan costs in model use, so the owner's price bands (250 and 1,000 documents) and their
margin can be checked. The owner's model and the market figures are in the
[site and pricing brief](../how-to/site-and-pricing-brief.md); the price page shows them as
"indicative, not yet decided". Recompute every table here with:

```
uv run python scripts/cost_model.py
```

Every assumption is a named constant at the top of that script.

## Sources

- **Tokens**: the [evaluation of 2026-12-22](eval-2026-12-22.md), two runs on the synthetic set
  (15 documents read, 27 requirements, 91 calls, all roles on `claude-sonnet-5-5`). Request sizes
  per role were measured by running the same scan with the gold provider and counting the system
  prompt, schema and document text of every request.
- **Prices**: the Claude API price list,
  [platform.claude.com/docs/en/about-claude/pricing](https://platform.claude.com/docs/en/about-claude/pricing),
  read 2026-12-24. Claude Sonnet 5.5: USD 2 per million input tokens, USD 10 per million output
  tokens; Batch API 50 % off both; on Amazon Bedrock, regional (EU) endpoints cost 10 % more than
  global ones. Bedrock's own EU price list was not read; the tables assume list price plus 10 %.
- **Exchange rate**: USD 1 = EUR 0.90, an assumption.

## What the evaluation measured

| | Run 1 | Run 2 |
|---|---|---|
| Input tokens | 401,841 | 405,493 |
| Output tokens | 39,528 | 40,047 |
| Calls | 91 | 91 |

That is 4,436 input tokens per call, and **USD 1.21 (EUR 1.08) per scan** at list price. About
1,900 tokens per call of that is the wrapper of the development route (`claude -p`), an estimate
from the measured request sizes; an API call adds about 300 (the structured-output tool prompt is
286 tokens on Sonnet 5.5). The synthetic documents are small (about 700 characters each), so the
per-document numbers below are an extrapolation, not a measurement.

Per role (request sizes measured on the synthetic set):

| Role | Calls | Scales with | Prompt and schema per call |
|---|---|---|---|
| claims | one per document read | documents | about 2,200 characters |
| summarize | one per topic with statements | topics (at most 28) | about 1,000 |
| compare | one per topic in two or more documents | topics | about 1,750 |
| triage | one per requirement | requirements × candidate passages | about 3,350, plus up to 200 passages |
| prepare | one per requirement that is not covered | requirements | about 1,300 |

## The model

- A real document averages 4,000 tokens (about 3,000 words); sensitivity below.
- A passage is consecutive blocks up to 6,000 characters (`PASSAGE_LIMIT`), on average three
  quarters full: about 1,670 tokens.
- **Triage sends up to 200 candidate passages per requirement** (`TRIAGE_MAX_PASSAGES`). Above about
  85 documents the corpus is larger than that, so each triage call reads about 335,000 tokens,
  whatever the number of documents.
- The full packs hold 120 requirements (ISO/IEC 27001) and 53 (ISO 9001): 173 for two standards.
  The demo scope is 27.
- Output: claims 15 % of the document, summaries 20 % and comparisons 5 % of the claims they read,
  triage 450 tokens, preparation 350 tokens for 60 % of the requirements.

## Cost per scan

EU endpoint (list price plus 10 %), no cached answers:

| Documents | Scope | Triage passages | Standard | Batch API | Per document | Per standard |
|---|---|---|---|---|---|---|
| 250 | 2 standards, full packs (173 req.) | 200 | EUR 121 | EUR 61 | EUR 0.48 | EUR 61 |
| 250 | 2 standards, full packs (173 req.) | 40 | EUR 30 | EUR 15 | EUR 0.12 | EUR 15 |
| 250 | 2 standards, demo scope (27) | 200 | EUR 23 | EUR 12 | EUR 0.09 | EUR 12 |
| 250 | 2 standards, demo scope (27) | 40 | EUR 8.93 | EUR 4.46 | EUR 0.04 | EUR 4.46 |
| 1,000 | 2 standards, full packs (173 req.) | 200 | EUR 136 | EUR 68 | EUR 0.14 | EUR 68 |
| 1,000 | 2 standards, full packs (173 req.) | 40 | EUR 45 | EUR 22 | EUR 0.04 | EUR 22 |
| 1,000 | 2 standards, demo scope (27) | 200 | EUR 38 | EUR 19 | EUR 0.04 | EUR 19 |
| 1,000 | 2 standards, demo scope (27) | 40 | EUR 24 | EUR 12 | EUR 0.02 | EUR 12 |

One scan of 250 documents against both full packs, per role (USD, EU, standard price):

| Role | Calls | Input tokens | Output tokens | USD |
|---|---|---|---|---|
| claims | 250 | 1,280,926 | 150,000 | 4.47 |
| summarize | 20 | 163,467 | 30,000 | 0.69 |
| compare | 20 | 168,985 | 7,500 | 0.45 |
| triage | 173 | 57,932,766 | 77,850 | 128.31 |
| prepare | 104 | 174,961 | 36,330 | 0.78 |
| **total** | 567 | 59,721,105 | 301,680 | 134.70 |

Average document size barely matters once triage is capped (250 documents, full packs):
1,500 tokens EUR 118, 4,000 tokens EUR 121, 10,000 tokens EUR 128.

### What this means

1. **Triage is 95 % of the cost**, and it grows with requirements times the passage cap, not with
   documents. Reading the documents (claims) costs about EUR 0.016 per document. Pricing on
   "documents per scan" is fair to the customer, but the cost driver is the number of standards and
   requirements in scope.
2. **Two levers cut the cost four to eight times**, neither built: the Batch API (a scan is not
   interactive; half price) and fewer triage passages (40 instead of 200; must pass the evaluation
   thresholds again first).
3. **A rescan of unchanged documents costs nearly nothing**: answers are cached per workspace by a
   hash of provider, model, prompt version and content. When documents change, triage mostly
   reruns, because its candidate passages change.
4. **The default token budget (3,000,000 per scan) refuses a real scan.** A 250-document scan against
   both full packs needs about 60 million tokens at the current cap. The budget must be set per plan
   before the first real scan.

## Margin at the indicated prices

Model use only; hosting, support and payment costs are not in these numbers. Current settings
(200 passages, standard price), both full packs.

| Offer (indicative) | Price | Model cost | Margin on model use |
|---|---|---|---|
| One scan, up to 250 documents, two standards, tokens included | EUR 750 to 950 | EUR 121 (batch: 61) | 84 to 87 % (batch: 92 to 94 %) |
| SaaS including tokens, up to 1,000 documents, four scans a year | EUR 249 to 349 a month (EUR 2,988 to 4,188 a year) | 4 × EUR 136 = EUR 544 a year, if all four are full rescans | 82 to 87 % (batch: 91 to 94 %) |
| Scan with one day of consultancy | EUR 1,950 to 2,450 | EUR 121 plus the day | depends on whose day |
| SaaS do it yourself, own key | EUR 99 to 149 a month | none: the customer pays the model | hosting only |
| Enterprise | from about EUR 7,500 a year | per agreement | per agreement |

The indicated prices hold even in the worst case modelled (full packs, every scan a full rescan,
no batch). With the demo scope (27 requirements) the model cost per 250-document scan is EUR 23.

## Bring your own key (design note, not built)

The do-it-yourself tiers (open source and SaaS with the customer's own key) need a model key that
belongs to the customer. Today the provider is chosen once per deployment from `LLM_PROVIDER`
(see [model provider port](llm-provider.md)), and the only real provider is the development route.

- **Per workspace, not per deployment.** A workspace holds its provider choice (`anthropic` or
  `bedrock`), model ids per role and the credential. The worker builds the provider for each scan
  from the workspace, not from global settings. The open-source deployment is a single workspace
  with the key in its environment.
- **The credential is write-only.** Stored encrypted per workspace, the same way as the source
  credentials planned in `add-source-onboarding`; the API never returns it (only the last four characters and
  when it was set); it never enters logs, events or the scan record. Setting it runs one small test
  call and records the outcome.
- **No fallback.** A rejected or exhausted key fails the scan with `usage_limit` or
  `provider_error` and a clear reason. A scan never falls back to the operator's key.
- **The data rule still holds.** Customer documents only go to an EU endpoint without
  provider-side retention. With their own key the customer holds the contract with the model
  provider; the settings screen asks them to confirm region and retention, and the provider refuses
  a model entry not marked as having no retention (`LLM_MODEL_NO_RETENTION`).
- **Metering stays.** Every call is still recorded with tokens in `llm_call`, so the customer sees
  what a scan cost them, and the token budget per workspace still applies.
- **Cache stays per workspace**, as it is now (`llm_result` is keyed by workspace).

Work: one OpenSpec change (`add-byok`), after the `anthropic` and `bedrock` providers
(`add-demo` tasks 6.1 and 6.2); gap 22 in [what we miss for a full SaaS](saas-gap-2026-12.md).
