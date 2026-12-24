---
status: draft
last_reviewed: 2026-12-24
---

# Cost per scan and the pricing model

What one scan costs in model use and how long it takes, so the owner's price bands (250 and 1,000
documents) and their margin can be checked. The owner's model and the market figures are in the
[site and pricing brief](../how-to/site-and-pricing-brief.md); the price page shows one price per
offer, labelled once as a proposal, not yet decided. Recompute every table here with:

```
uv run python scripts/cost_model.py
```

Every number is a named constant at the top of that script, marked measured, computed or
extrapolated.

## Sources

- **A measured scan of a real-size synthetic set** (24 December). `scripts/build_realsize_set.py`
  writes the documents of Kanaalzicht Demo B.V., a fictional IT service provider: policies,
  procedures, work instructions, registers, minutes and plans on twenty subjects, in Dutch, built
  from our own sentences (no copied text, no text of a standard). 60 documents, 2,700 to 9,000 tokens
  each, 4,900 on average, 594 passages. One scan with the development route (`claude -p`, alias
  `sonnet`, which now resolves to `claude-sonnet-5-6`), the demo scope (27 requirements),
  `TRIAGE_MAX_PASSAGES=40`, `LLM_CONCURRENCY=3`, local database. Scan `9db13d85`: succeeded, 148
  calls, none failed.
- **Computed without a model**: which passages triage sends at 250 and 1,000 documents of the same
  set, for the demo scope and both full packs, at 40, 80 and 200 passages, with the pipeline's own
  candidate selection (`SENT_CHARS` in the script).
- **Prices**: the Claude API price list,
  [platform.claude.com/docs/en/about-claude/pricing](https://platform.claude.com/docs/en/about-claude/pricing),
  read 2026-12-24. Claude Sonnet 5.5 and 5.6: USD 2 per million input tokens, USD 10 per million
  output tokens, the same rate up to the 1M context window; Batch API 50 % off both; on Amazon
  Bedrock, regional (EU) endpoints cost 10 % more than global ones. Bedrock's own EU price list was
  not read; the tables assume list price plus 10 %.
- **Exchange rate**: USD 1 = EUR 0.90, an assumption.

## What the scan measured

60 documents, 27 requirements, 40 passages per triage call. Claims for 23 documents came from the
answer cache of an earlier, stopped run of the same set; their tokens are the cached answers' own.

| Role | Calls | Input tokens | Output tokens | USD (list, global) |
|---|---|---|---|---|
| claims | 60 | 427,680 | 213,300 | 2.99 |
| summarize | 20 | 198,236 | 20,584 | 0.60 |
| compare | 20 | 223,116 | 19,164 | 0.64 |
| triage | 27 | 930,242 | 22,034 | 2.08 |
| prepare | 21 | 39,856 | 6,446 | 0.14 |
| **total** | 148 | 1,819,130 | 281,528 | 6.45 |

- **Duration**: 9 min 24 s wall time, about 12 minutes without the cached claims (6.6 s per
  document at three calls at once). Per phase: claims 6.6 s per document, summarize and compare
  3.7 min together, triage 63 s for 27 calls, preparation 27 s.
- **Result**: 1,923 claims, 16 contradictions, 27 proposals (6 conform, 12 minor, 1 major,
  8 unclear), one quote dropped by the quote check. There is no gold set for this set, so this says
  nothing about quality; quality is the [evaluation](eval-2026-12-22.md)'s job.
- **On the API, EU endpoint**: EUR 6.16 for this scan, EUR 0.10 per document.

### What the numbers are made of

- **2.18 characters per token** for this Dutch text with its passage markup (fitted on the 27
  triage calls: input tokens against the characters sent, r = 0.997). The model before this one
  assumed 2.7, so it undercounted text by a fifth.
- **Passages are sections, not 6,000-character blocks.** Markdown and DOCX are cut at every
  heading; the average passage here is 1,080 characters (about 500 tokens), not the 1,670 tokens
  the earlier model assumed. Triage at 200 passages sends about 130,000 tokens per call at 250
  documents, not 335,000.
- **Claims write a lot**: 3,555 output tokens per document, 73 % of what they read (the earlier
  model assumed 15 %). The schema caps a document at 40 claims, so this stops at about 4,400.
  Summarize and compare read those claims: together 7,000 input tokens per document.
- **Wrapper**: the development route adds about 1,050 tokens to every call (measured with a minimal
  call); on the API the structured-output tool prompt is 286. The API figures below subtract the
  difference per call.

## The model

At 250 and 1,000 documents: claims, summarize and compare per document as measured; triage per
requirement from the exact passages it would send; preparation for 78 % of the requirements (21 of
27 measured). **Extrapolated**: summarize and compare are assumed to grow in line with the
documents (they read the claims); the share of requirements needing preparation is taken from the
demo scope; durations scale triage by its input and the rest by documents. The full packs hold 120
requirements (ISO/IEC 27001) and 53 (ISO 9001), 173 together.

One scan of 250 documents against both full packs, 200 passages (API, EU endpoint, standard price):

| Role | Calls | Input tokens | Output tokens | USD |
|---|---|---|---|---|
| claims | 250 | 1,808,786 | 908,199 | 13.55 |
| summarize and compare | 40 | 1,755,633 | 165,617 | 5.62 |
| triage | 173 | 23,122,842 | 141,168 | 52.13 |
| prepare | 135 | 255,386 | 41,309 | 0.79 |
| **total** | 598 | 26,942,647 | 1,256,292 | 72.08 |

## Cost and duration per scan

API, EU endpoint (list price plus 10 %), no cached answers. Tokens as the development route counts
them; duration at three and at eight calls at once (`LLM_CONCURRENCY`).

| Documents | Scope | Passages | Tokens | Standard | Batch API | Per document | Duration (3 / 8 at once) |
|---|---|---|---|---|---|---|---|
| 250 | both full packs (173) | 200 | 28.2 M | EUR 65 | EUR 32 | EUR 0.26 | 71 min / 27 min |
| 250 | both full packs (173) | 80 | 15.4 M | EUR 40 | EUR 20 | EUR 0.16 | 57 min / 21 min |
| 250 | both full packs (173) | 40 | 11.4 M | EUR 32 | EUR 16 | EUR 0.13 | 53 min / 20 min |
| 250 | demo scope (27) | 200 | 8.8 M | EUR 26 | EUR 13 | EUR 0.10 | 48 min / 18 min |
| 250 | demo scope (27) | 40 | 6.0 M | EUR 20 | EUR 10 | EUR 0.08 | 45 min / 17 min |
| 1,000 | both full packs (173) | 200 | 48.3 M | EUR 129 | EUR 64 | EUR 0.13 | 3.4 h / 78 min |
| 1,000 | both full packs (173) | 80 | 33.0 M | EUR 98 | EUR 49 | EUR 0.10 | 3.2 h / 71 min |
| 1,000 | both full packs (173) | 40 | 27.5 M | EUR 88 | EUR 44 | EUR 0.09 | 3.1 h / 69 min |
| 1,000 | demo scope (27) | 200 | 24.5 M | EUR 81 | EUR 40 | EUR 0.08 | 3.0 h / 67 min |
| 1,000 | demo scope (27) | 40 | 20.5 M | EUR 73 | EUR 36 | EUR 0.07 | 2.9 h / 65 min |

### What this means

1. **A full scan costs about half of what the extrapolation said**: EUR 65 instead of 121 at 250
   documents, EUR 129 instead of 136 at 1,000. Passages are smaller than assumed (triage cheaper),
   claims write far more than assumed (reading the documents dearer).
2. **Triage is still the largest part at 250 documents (72 %)**, and it grows with requirements times
   the passage cap. At 1,000 documents reading the documents (claims, summarize, compare) is the
   larger part (54 %), and it grows with every document.
3. **Two levers, neither built**: the Batch API (a scan is not interactive; half price, and the
   duration above no longer holds) and fewer triage passages (see below; not without a real-size
   gold set).
4. **A rescan of unchanged documents costs nearly nothing**: answers are cached per workspace by a
   hash of provider, model, prompt version and content. When documents change, triage mostly reruns,
   because its candidate passages change.
5. **A scan is not quick**: about an hour at 250 documents and three at 1,000 with three calls at
   once; with eight, under half an hour and a bit over an hour. The price page's "we will measure it
   in the first scans" still holds for real documents.

## Token budget per scan

The default `TOKEN_BUDGET` (3 million) refused a real scan; it is now the budget of the `trial`
plan only. Every workspace has a plan, set by the operator, and the plan gives the budget
([configuration](configuration.md#token-budget-per-plan)): 36 million tokens for up to 250
documents (one scan, or a scan with consultancy), 62 million for up to 1,000, 150 million for
enterprise and the own-key plans (guard only). These are the full scans above plus about 25 %.
The estimate before any call was rebuilt on the measured roles: 2.13 million against 2.10 million
used on the measured scan; 28.2 million for 250 documents against both full packs, under the 36
million budget (`tests/test_plans.py`), and 48.5 million for 1,000, under 62 million.

## Triage passage cap

Tried on the evaluation set (eighteen files, 57 candidate passages per requirement) on 24 December.

| Cap | Passages sent | Result |
|---|---|---|
| 200 | all 57 | the round-3 evaluation of 22 December: all thresholds met; ISO 9001 10 of 12 within accepted; 21 of 27 equal to gold |
| 80 | all 57 | the same requests as 200, so the same result; not rerun |
| 40 | 40 of 57 | two runs: all thresholds met, ISO 27001 15 of 15 within accepted (threshold 12) in both runs, runs agree on 15 of 15; but ISO 9001 drops to 8 of 12 within accepted and 19 of 27 equal to gold: 9001 4.3 and 6.2 go from conform to unclear, 10.2 from conform to minor (the passages that showed them were cut) |

**The default stays 200.** Cap 40 passes the thresholds with margin on ISO 27001, but loses
evidence on ISO 9001, which has no threshold yet. Two things limit what this shows: the 40 runs ran
on `claude-sonnet-5-6` (the alias moved) while the 22 December baseline ran on `claude-sonnet-5-5`,
and was not rerun on 5.6; and on a real corpus the cut is far harsher (40 of 2,521 passages at 250
documents, against 40 of 57 here). A cap below 200 needs a gold set at real size first.

## Margin at the proposed prices

On 24 December the owner asked for one price per offer instead of ranges. Each price below is a round
number inside his first proposal; the price page shows them once labelled as a proposal, not yet
decided ([issue #10](https://github.com/MWest2020/theauditflow/issues/10)). Model use only;
hosting, support and payment costs are not in these numbers. Both full packs, 200 passages,
standard price, every scan a full rescan: the worst case modelled.

| Offer | Price (excl. VAT) | First proposal | Model cost | Margin on model use |
|---|---|---|---|---|
| Audit-prep scan: up to 250 documents, both standards, model use included | EUR 850 one-off | EUR 750 to 950 | EUR 65 (batch: 32) | 92 % (batch: 96 %) |
| Scan with one advice day (8 hours) | EUR 2,250 one-off: the scan plus EUR 1,400 for the day | EUR 1,950 to 2,450 | EUR 65 plus the day | 92 % on the scan; the day is in the market's EUR 800 to 1,500 |
| Subscription with model use: up to 1,000 documents, both standards, four scans a year | EUR 299 a month, annual (EUR 3,588 a year) | EUR 249 to 349 a month | 4 × EUR 129 = EUR 516 a year | 86 % (batch: 93 %) |
| Subscription with own model key (not built) | EUR 129 a month, annual (EUR 1,548 a year) | EUR 99 to 149 a month | none: the customer pays the model | hosting only |
| Open source | EUR 0 | free | none | n/a |
| Large: up to 3,000 documents, both standards, four scans a year, one advice day | EUR 7,500 a year | from about EUR 7,500 | about EUR 266 a scan, 4 × = EUR 1,064 a year (extrapolated: the 1,000-document passages, documents scaled) | 86 % before the advice day |
| Consultant bundle: ten scans of up to 250 documents, valid two years | EUR 5,950 (ten for the price of seven) | "ten for seven" | 10 × EUR 65 = EUR 650 | 89 % |
| Separate advice day | EUR 1,400 | n/a | none | n/a |

Durations on the price page follow the table above: about an hour for a scan of 250 documents
(71 minutes at three calls at once), a few hours for 1,000 (3.4 hours; 78 minutes at eight).

## Limits of the measurement

- **Synthetic documents**: every sentence of the set states who does what and how often, so it is
  denser in claims than a real policy with its introductions and background. Real documents
  probably write fewer claims per token; the claims cost here is on the high side.
- **Formats**: Markdown and plain text only. PDF and DOCX cut passages differently (pages,
  headings); a register in plain text is one passage (ten passages over 6,000 characters, at most
  8,400), where an XLSX sheet is cut by rows.
- **One run, one model**, the development route: one measured scan, `claude-sonnet-5-6`. Token
  counts of the API should match up to the wrapper difference; the durations will not (the API runs
  more calls at once, and the development route's latency is its own).
- **Extrapolated, not measured**: summarize and compare beyond 60 documents, preparation for the
  full packs, every duration beyond 60 documents.
- **The earlier model** (from the 22 December evaluation: 15 documents of about 700 characters)
  extrapolated per document and is replaced by this page; its eval-set numbers still stand in the
  [evaluation report](eval-2026-12-22.md).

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
