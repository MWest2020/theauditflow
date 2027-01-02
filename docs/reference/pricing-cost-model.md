---
status: draft
last_reviewed: 2027-01-02
---

# Cost per scan and the pricing model

What one scan costs in model use and how long it takes, and the offers built on it: every offer is
capped on **tokens**, not on a number of scans (owner, 24 December). The owner's earlier model and the
market figures are in the [site and pricing brief](../how-to/site-and-pricing-brief.md); which model
does which role is measured in the [model choice](model-choice.md). Recompute every table here with:

```
uv run python scripts/cost_model.py
```

The price page takes its scan and rescan token numbers and the requirement count from the same script when
the site is built (`scripts/build_site.py`). Every number is a named constant at the top of that script, marked measured, computed or extrapolated;
a test checks that the script prices the same model per role as `models/profiles.yaml`.

The tables below are direct calls without the [prompt cache](llm-provider.md#prompt-cache), which came later
(30 December), so they err high. At 250 documents the cache saves only on our own prompts.

## Sources

- **Measured scans of a real-size synthetic set** (24 December). `scripts/build_realsize_set.py`
  writes the documents of Kanaalzicht Demo B.V., a fictional IT service provider, in Dutch, from our own
  sentences (no copied text, no text of a standard): 60 documents of 2,700 to 9,000 tokens, 594
  passages. Development route (`claude -p`), demo scope (27 requirements), local database:
  `9db13d85` (Sonnet for every role, 40 passages), `cf7658cd` (Haiku reads, Sonnet judges, 40
  passages), `b5e8e55d` (default profile with selection, 200 passages), `2548344a` and `fcca9c98`
  (rescans with 3 of the 60 documents changed, one passage each; the second with the selection memory).
- **Computed without a model**: which passages triage would send at 250 and 1,000 documents of the
  same set, for the demo scope and both full packs, at 40, 80 and 200 passages (`SENT_CHARS`).
- **Prices**: the Claude API price list,
  [platform.claude.com/docs/en/about-claude/pricing](https://platform.claude.com/docs/en/about-claude/pricing),
  read 2026-12-24. Claude Sonnet 5.6: USD 2 in, USD 10 out per million tokens at any prompt length.
  Claude Haiku 5.5: USD 0.10 in, USD 0.50 out for prompts up to 100,000 tokens, USD 0.50 and 2.50
  above. Batch API 50 % off. On Amazon Bedrock regional (EU) endpoints cost 10 % more than global ones;
  the tables assume list price plus 10 %.
- **Exchange rate**: USD 1 = EUR 0.90, an assumption.

## Where the EUR 60 to 65 came from, and what it is now

The earlier model ran every role on Sonnet, and triage sent up to 200 candidate passages per
requirement to Sonnet: 173 calls (the packs then) of about 134,000 tokens each at 250 documents, 82 % of the tokens of
a scan. Reading the documents was never the expensive part. Now Haiku reads, summarises, compares and
picks the passages each requirement needs (at most 24, `TRIAGE_SELECT_PASSAGES`); Sonnet judges each
requirement on those passages only.

One scan of 250 documents against both full packs, 200 passages, API, EU endpoint, standard price:

| Role | Model | Calls | Input tokens | Output tokens | USD |
|---|---|---|---|---|---|
| claims | Haiku | 250 | 1,808,786 | 2,645,789 | 1.63 |
| summarize and compare | Haiku | 41 | 2,480,172 | 960,252 | 0.80 |
| select | Haiku | 528 | 24,040,043 | 944,149 | 3.12 |
| triage | Sonnet | 176 | 3,043,953 | 139,346 | 7.93 |
| prepare | Haiku | 137 | 281,580 | 98,813 | 0.07 |
| **total, default profile** | | 1,132 | 31,654,534 | 4,788,350 | **13.56** |
| total, Sonnet for every role (before) | | 604 | 27,768,307 | 1,592,087 | 77.58 |

Haiku writes about twice as many claims as Sonnet and reads the candidates in parts of at most
120,000 characters, so the default profile uses more tokens (36.4 million against 29.4) but costs a
sixth. Selection keeps every Haiku call under its price step at 100,000 tokens.

Since 25 December 2026 the claims prompt gives a claim an optional second topic and the comparison
covers three more topics and the claims that fit none (so contradictions across topic labels are found;
[variance report](eval-2026-12-25-variance.md)). Measured on the ISO cloud and privacy set, that adds
29 % to the claims' output and 24 % / 40 % to the input and output of summarize and compare; the
tables apply it (`CLAIMS2_OUT`, `LANDSCAPE2_IN`, `LANDSCAPE2_OUT` in the script). At 250 documents a scan
goes from USD 13.02 to 13.56, still about EUR 12; at 1,000 documents from EUR 26 to 31, because there the
summary and comparison prompts are above Haiku's price step at 100,000 tokens, so their growth is
billed at five times the rate.

## Cost per scan

API, EU endpoint, no cached answers. Tokens as the development route counts them. A rescan is the
measured rescan with 5 % of the documents changed (one passage each), scaled per role.

| Documents | Scope | Profile | Tokens | Standard | Batch API | Rescan, 5 % changed | Duration (3 / 8 calls at once) |
|---|---|---|---|---|---|---|---|
| 250 | both full packs (176) | economy (default) | 36.4 M | EUR 12 | EUR 6.10 | 4.1 M, EUR 2.57 | 72 min / 27 min |
| 250 | both full packs (176) | quality | 29.4 M | EUR 70 | EUR 35 | 8.2 M, EUR 18 | 72 min / 27 min |
| 250 | demo scope (27) | economy | 12.8 M | EUR 3.77 | EUR 1.89 | 2.7 M, EUR 0.84 | 48 min / 18 min |
| 1,000 | both full packs (176) | economy | 67.0 M | EUR 31 | EUR 16 | 11.5 M, EUR 12 | 3.5 h / 78 min |
| 1,000 | both full packs (176) | quality | 51.8 M | EUR 146 | EUR 73 | 15.0 M, EUR 36 | 3.5 h / 78 min |

Durations are the Sonnet timings of scan `9db13d85` scaled, so on the safe side: Haiku is faster per
token, and the API runs more calls at once than the development route.

## Rescans: unchanged documents are not read again

Measured on the real-size set: a full scan with the default profile, then 3 of the 60 documents
changed (one passage each), then a rescan.

| What | Full scan | Rescan without selection memory (`2548344a`) | Rescan with it (`fcca9c98` plus the reading of `2548344a`) |
|---|---|---|---|
| claims | 60 documents, 899,515 tokens | 3 documents, 43,473 | 3 documents, 43,473 |
| summarize and compare | 39 calls, 645,377 | 22 calls, 411,517 | 22 calls, 411,517 |
| select | 68 calls, 3,325,320 | 40 calls, 2,110,520 | 27 calls, 97,892 |
| triage | 27 requirements, 487,250 | 24 requirements, 449,324 | 7 requirements, 132,875 |
| prepare | 21 calls, 59,657 | 20 calls, 58,441 | 5 calls, 13,206 |
| **total** | 5.42 M | 3.07 M (57 %) | 0.70 M (13 %) |

How it works:

- A document whose bytes and extractor did not change is not extracted again (`document_version` by
  hash). Its claims come from the cache: model answers are keyed by a hash of provider, model, prompt
  version, prompt, schema and content, and the content of a document's claims call is its own text.
- Claim ids are a hash of the document and the quote's place, not a running number, so one changed
  document no longer renumbers the claims of every later document; summaries and comparisons are paid
  for again only for the topics a changed document has claims in (11 of 20 here).
- The selection memory (`selection_memory`) keeps, per requirement, whether each candidate passage (by
  document and text) was kept. A rescan asks the select role only about passages it has not seen; with
  nothing new there is no call, and triage gets exactly the passages it got before, so its answer comes
  from the cache. Without it a model choosing again chose a little differently every time, and 24 of 27
  requirements went to Sonnet again.
- Keys include the requirement's own wording and the prompt version, so a new pack version or prompt is
  a new request, never a stale answer.

A rescan of 250 documents with 5 % changed: about 4.1 million tokens, EUR 2.57. With no changes: nothing
(`tests/test_rescan_and_scope.py`).

## Offers: capped on tokens

Every offer with model use has a **token allowance** (`src/theauditflow/allowance.py`): what the models
may read and write, across all its scans. Within it a customer scans and rescans as often as they like.
A scan's budget is the smaller of its plan's per-scan guard and what is left; when the allowance runs out
the scan stops cleanly (the rest `not_assessed`), and the next scan reuses everything already read. The
operator grants tokens with `theauditflow allowance` (see [configuration](configuration.md#token-allowance)).

| Offer | Price (excl. VAT) | Tokens | What that is in scans | Model cost if every token is used: full scans / rescans only | Margin on model use |
|---|---|---|---|---|---|
| Audit-prep scan | EUR 595 one-off | 75 M, six months | one full scan of 250 documents against two standards (36 M) and about nine rescans | EUR 25 / 47 | 96 % / 92 % |
| Audit-ready | EUR 69 a month, cancel monthly; or EUR 690 a year (10 × 69, two months free) | 40 M a month, two months roll-over | a full scan of 250 documents (36 M) every month, with about one rescan (4 M) left over; more with rolled-over allowance | EUR 13 / 25 | 81 % / 64 % |
| Audit-ready Plus | EUR 149 a month, cancel monthly; or EUR 1,490 a year (10 × 149, two months free) | 100 M a month, two months roll-over | a full scan of 1,000 documents (67 M) every month, plus rescans; an hour's review each quarter | EUR 33 / 63 | 78 % / 58 % |
| Top-up | EUR 29 | 20 M, twelve months | about five rescans of 250 documents | EUR 7 / 13 | 77 % / 57 % |
| Scan with an advice day | EUR 1,745 | as the audit-prep scan | the scan plus EUR 1,150 for the day | as the scan | the day in the lower half of the market's EUR 800 to 1,500 |
| Allowance for consultants | EUR 2,450 one-off | 750 M, two years | about twenty full scans of 250 documents, spread over clients | EUR 251 / 471 | 90 % / 81 % |
| Large | EUR 3,450 a year | 1,500 M a year | more standards or more than 3,000 documents, an advice day, own processing agreement | EUR 502 / 942 | 85 % / 73 % |
| Longer backup retention (planned) | EUR 9 a month for 90 days, EUR 19 for a year | none | backups are kept 30 days with every subscription | storage only | above 90 % |
| Own model key (not built) | EUR 39 a month | none: the customer pays the model | unlimited scans | hosting only | n/a |
| Open source | EUR 0 | n/a | n/a | n/a | n/a |

EUR 0.33 per million tokens in full scans, EUR 0.63 in rescans (they lean more on Sonnet). Model use only;
hosting (assumed EUR 5 per workspace a month in the launch table), support and payment costs are not in the
margins above.

**Decided.** The owner accepted these prices on 25 December 2026 ("de onderstaande prijzen lijken me
redelijk": scan EUR 595, Audit-klaar EUR 69 a month, Plus EUR 149 a month, advice day EUR 1,150, backup
retention EUR 9 / EUR 19), and the launch offer for the first ten. The site no longer labels them as a
proposal ([claims](site-claims.md), C31). The price page states that the scan is automated software (no
consultant works on it; the one-off scan includes one hour online to go through the outcome) and that the
advice day is eight hours with an auditor or consultant, because the two were easy to confuse.

### Where these prices sit: the lower middle, to take share first

The owner (24 December): not at the top of the market; take share first, then raise prices after
features or upsell, for example backups kept longer than the standard period. The earlier proposal
(EUR 750, 99, 199) put the subscription at the top of the Dutch ISMS tools' entry range.

| Offer | Market (Dutch figures, December 2026, [brief](../how-to/site-and-pricing-brief.md)) | Before | Now |
|---|---|---|---|
| Subscription, entry | ISMS tools EUR 49 to 109 a month | EUR 99 (top) | EUR 69 (lower middle) |
| Subscription, larger | full ISMS tools EUR 1,850 to 4,250 a year | EUR 199 a month (EUR 2,388 a year) | EUR 149 a month (EUR 1,490 a year, two months free), and Large at EUR 3,450 a year |
| One-off scan | cheap fixed-price baselines EUR 795 to 1,450 (with a consultant), gap analyses EUR 2,500 to 7,500 | EUR 750 | EUR 595: under the baselines, because it is the tool, not a consultant |
| Advice day | consultant EUR 800 to 1,500 a day | EUR 1,400 | EUR 1,150 |

Upgrade paths, so the lower start does not lock the price in:

- **Features.** When the four-page summary report, the EU model route for customer documents and the
  own-key subscription are built, the price for new customers can go up; customers keep the price of their
  running contract for its term.
- **Backup retention.** Every subscription keeps backups 30 days (planned, with a tested restore); 90 days
  for EUR 9 a month and a year for EUR 19 a month. Cost is storage of one workspace's database dump, cents a
  month.
- **More tokens** as top-ups, then Plus, then Large.

### Launch offer: the first ten customers

As stated on the price page: "the first 10 customers who take a 1-year Audit-klaar Plus get a free advice
day; a 1-year Audit-klaar gets a half day" (an advice day is eight hours with an auditor or consultant, a half
day four hours). Decided by the owner on 25 December 2026.

| Subscription, one year | Revenue | Model use if every token is used: full scans / rescans only | Hosting | The hours at list price | Left in year one |
|---|---|---|---|---|---|
| Audit-ready | EUR 690 | EUR 161 / 301 | EUR 60 | 4 hours, EUR 575 | EUR -246 to -106 |
| Audit-ready Plus | EUR 1,490 | EUR 402 / 754 | EUR 60 | 8 hours, EUR 1,150 | EUR -474 to -122 |

A year costs ten months: two months free (the owner, 25 December 2026, [#17](https://github.com/MWest2020/theauditflow/issues/17):
"Ja, jaarprijs mag 2 maanden eraf"; before, a year was 12 × the monthly price, EUR 828 and EUR 1,788).
With the launch offer, a customer who uses every token makes the first year cost EUR 106 to 474 more
than it brings in, with the founder's hours valued at list price. A customer who uses a quarter of the
allowance leaves EUR -20 to 15 (Audit-ready) and EUR 91 to 180 (Plus). From the second year, without the
hours, a year leaves EUR 331 to 469 (Audit-ready) and EUR 676 to 1,028 (Plus) even if every token is used. Ten customers is ten days of the founder's time;
fifty would be fifty days, about a quarter of a working year, so the offer stops at ten (or turns into
half days from customer eleven).

Why tokens and not scans, and the measured cost per scan, are unchanged:

- **Tokens, not scans**, per the owner: a token is the same whatever the scan size, so a small company
  and a large one pay for what is read, and the app shows the tokens per scan.
- **Turnaround**: the scan takes about an hour at 250 documents; the outcome with the automatic triage
  within one working day after read access. Findings per chapter as soon as that chapter is done is not
  built yet (roadmap).

## Retention

Scan results, decisions and app access stay for as long as a subscription runs, and for at least two
years after a one-off scan; nothing is deleted on a timer. Deletion on request, or at the end of a
contract, is one operator command for the whole workspace ([data model](data-model.md#retention-and-deletion)).

## Token budget per scan

Each plan still has a budget per scan, a guard against a runaway scan: 45 million tokens for the audit
scan and the advice-day scan, 80 million for the subscriptions, 150 million for enterprise and the
own-key plans ([configuration](configuration.md#token-budget-per-plan)). These are the full scans above
plus 19 to 24 % (`tests/test_plans.py` asks at least 10 %). The estimate before any call follows the default profile: 5.42
million tokens against 5.42 million used on scan `b5e8e55d`.

## Limits of the measurement

- **Synthetic documents**: every sentence states who does what and how often, so the set is denser in
  claims than real policies; claims cost is on the high side.
- **Formats**: Markdown and plain text only; PDF and DOCX cut passages differently.
- **Selection at real size is measured for cost, not quality.** The evaluation set has 57 candidate
  passages per requirement; on a real corpus selection keeps 24 of 200. A real-size gold set is the next
  check before a customer depends on it.
- **Rescan shares are from one rescan of 60 documents** and are applied per role at 250 and 1,000
  documents; how many topics a change touches grows with the set, so the 1,000-document rescan is a
  rough figure.
- **Development route only.** Token counts on the API should match up to the wrapper difference (about
  1,050 tokens per call here, 286 on the API, corrected in the tables); durations will not.
- **The token allowance counts every token alike**, Haiku's and Sonnet's. A workload made almost only of
  Sonnet tokens would cost up to EUR 2.30 per million; no scan shape measured comes close, but a customer
  with very few documents and many requirements would sit nearer to it.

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
