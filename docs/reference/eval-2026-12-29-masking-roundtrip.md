---
status: draft
last_reviewed: 2026-12-29
---

# Masking round trip with the Anthropic API, 29 December 2026

The [evaluation of 26 December](eval-2026-12-26-pseudonymisation.md) measured span leaks offline and
ran masked scans through `claude_cli`. This one asks the remaining questions with the new `anthropic`
provider ([model provider](llm-provider.md)): what leaves the host, how the model sends placeholders
back, and whether restoring them gives the original values in quotes, model text and the report.
Synthetic data only. The site claims nothing from this page ([site claims](site-claims.md)).

## Setup

- **Documents**: the fifteen text forms of the Noordwal demo set, with synthetic direct identifiers
  planted in their own sections (`evaluation_roundtrip.plant_demo`, seed 29): 15 people (95
  occurrences, a pool that recurs across documents, with initials, particles, double surnames, upper
  case and line breaks), 17 e-mail addresses, 18 phone numbers and 6 IBANs. The organisation's name is
  a dictionary term, as an owner would enter it.
- **Masking**: on, our own recogniser instance in the cluster (`lantri-recogniser`, OpenAnonymiser
  Light v1.3.0, reached through a port-forward), patterns-2, never-defaults-1.
- **Run**: `tests/test_masking_roundtrip_live.py`, one full scan per run through the API, every request
  that passed the guard and every answer kept in memory only, then the overview and the xlsx export
  read through the API. Profiles `quality` (Sonnet 5.6 for every role) and `economy` (Haiku 5.5 reads,
  selects and writes, Sonnet 5.6 judges), two runs each. Counts per run in `eval/masking-roundtrip/`;
  no value is written anywhere.
- **Stress probe**: the masked passages that carry a person placeholder (20 per run) sent again with
  three free-text tasks that invite a model to change placeholders, with no word about them in the
  prompt: an English summary naming who does what, a Dutch rewrite in the possessive, and an e-mail
  greeting each person by first name. Model: the triage model for `quality`, the claims model for
  `economy`.

## What left the host

| | quality 1 | quality 2 | economy 1 | economy 2 |
|---|---|---|---|---|
| Requests (after the guard) | 97 | 98 | 124 | 125 |
| Characters sent (system and user) | 929,628 | 935,027 | 992,465 | 999,066 |
| Planted values found whole in any request (of 56) | 0 | 0 | 0 | 0 |
| People with a name part of four or more letters found as a word (of 15) | 0 | 0 | 0 | 0 |
| Requests with the organisation's name | 0 | 0 | 0 | 0 |
| Requests refused by the guard | 0 | 0 | 0 | 0 |

The masker replaced 223 spans per scan (dictionary 21, patterns 45, recogniser 157) with 88 distinct
placeholders. 148 PERSON and 16 ADDRESS spans against 95 planted person occurrences and no planted
address: the recogniser also masks role words and table text, the over-masking of the earlier
evaluation. Fifteen people is a small sample: it shows no leak here, not a leak rate; the rate is the
26 December measurement (5 of 1,000 names).

## How the placeholders came back

A placeholder is **intact** when the answer has it exactly as sent; **flagged** when it is
placeholder-shaped but not one of the request's (restored as "[unknown reference]" and counted);
**unflagged** when the code is still in the text after restoring, because the model changed its form
beyond the placeholder shape. In these runs unflagged codes were neither decoded nor counted.

| | Intact | Flagged | Unflagged |
|---|---|---|---|
| Scans, Sonnet 5.6 (quality, two runs) | 375 | 0 | 0 |
| Scans, Haiku 5.5 and Sonnet 5.6 (economy, two runs) | 109 | 0 | 0 |
| Probe, Sonnet 5.6 (6 tasks x 20 passages, 384 placeholders sent) | 520 | 0 | 0 |
| Probe, Haiku 5.5 (6 tasks x 20 passages, 318 placeholders sent) | 372 | 0 | **70 (15.8 %)** |

- Sonnet 5.6 kept every placeholder exact, also when translating, inflecting ("[PERSON-…]'s taak") and
  greeting people "by first name" (it greeted the placeholder).
- Haiku 5.5 changed 70 of 442 placeholder uses in the probe: it dropped the brackets (`PERSON-CODE`,
  `ORG-CODE`) or only the opening one (`PERSON-CODE]`), most often in the greeting task (54 of 70).
  It never guessed a value; the text shows a code where a name should be. In the scans themselves
  Haiku changed none (109 uses), but its free text there carried no placeholder at all: it wrote
  statements without naming people.
- In these runs `restore` replaced only exact placeholder shapes of the request; a bracket-less code of
  that request was left as it is. Since issue #23 it restores those too, on an exact type and code
  match with a placeholder of the same request only, and counts them separately (below).

### After restoring unbracketed codes (issue #23)

`restore` now also decodes `PERSON-CODE`, `PERSON-CODE]` and `[PERSON-CODE` when type and code equal a
placeholder the request carried (ADR 0014); any other code of a known type, bracketed or not, becomes
"[unknown reference]". The scan's masking report counts the restorations as `unbracketed_restored`.

- **Offline**: every unflagged form recorded in economy run 2 (`PERSON-CODE` 12, `PERSON-CODE]` 7,
  `ORG-CODE` 4) is a form the new rule accepts; economy run 1 recorded no forms. Tests cover the
  bracketless, half-bracketed, possessive ("'s") and punctuated forms, codes from another request, and
  quotes (stored as document text, so an unbracketed code in a quote drops the quote, as before).
- **Live, Haiku 5.5** (probe only, no scan: `test_live_probe_on_masked_passages`, the planted set's
  passages masked by our recogniser, the first 20 with a person placeholder, three tasks, 180
  placeholders sent; counts in `eval/masking-roundtrip/2026-12-29-probe-economy-unbracketed.json`).
  Both rules counted on the same answers:

| Placeholder uses in the answers (219) | Earlier rule | Current rule |
|---|---|---|
| Restored to the value | 179 (81.7 %) | 219 (100 %) |
| Left in the text as a code | 40 (18.3 %) | 0 |
| "[unknown reference]" | 0 | 0 |

  The 40 were 35 in the greeting task and 5 in the English summary; the Dutch possessive task kept
  every bracket this time. Cost: 24,037 tokens in, 37,106 out, about USD 0.02.

## Decoding in quotes, model text and the report

Quality run 2 (the run with the stored-text checks; quality run 1 measured the same on screen only):

| Check | Result |
|---|---|
| Quotes the model sent back with a placeholder in them | 79 |
| Quotes shown (overview), found literally in the documents | 209 of 209 |
| Quotes shown that carry a planted value (restored as the document's own characters) | 28 |
| Quotes dropped because they cut a placeholder | 0 (3 dropped by the usual quote checks) |
| Model texts (statements, summaries, contradictions) with a placeholder of their request | 29 |
| Of these, restored and found verbatim in the stored text | 29 of 29 |
| Distinct placeholders used in model text; restored to the documents' own spelling | 20 of 20 |
| Placeholders, codes or "[unknown reference]" left in 348 stored model texts, the overview and the xlsx | 0 |

The economy runs show the same: 175 and 176 quotes, all literal, 7 and 9 with a planted value, nothing
left in 281 and 290 stored texts or the export.

Not measured: a value written in more than one way. Placeholders are keyed on the normalised value,
so "ANOUK BAKKER" and "Anouk Bakker" share one, and model text restores to the first spelling seen;
quotes keep the document's own characters. The planted pool spells each person one way.

## Provider findings

- **Thinking counts against the output limit.** In the first economy run Haiku 5.5 spent a whole
  1,500-token probe limit on thinking and the call failed as `truncated`. The provider now adds
  12,000 tokens of headroom to each call (`THINKING_HEADROOM`); only tokens used are paid for.
- **The API does not enforce string lengths or array sizes.** Haiku wrote an action over 300
  characters (3 times) and a summary of more than five statements (once) in economy run 2; each was
  refused by our schema check and succeeded on its retry. Economy run 1 ended `partial` (before the
  failure counts were recorded); the likely cause is one such answer failing twice.

## Cost

Tokens per run: quality 557,000 and 562,000 (scan) plus about 49,000 each (probe); economy 601,000 and
600,000 plus about 60,000 each. About USD 4.80 in all at list price, including the first economy run that stopped in the
probe.

## Verdict

With masking on, no planted e-mail address, phone number, IBAN, person name or the organisation's
name reached the API in four scans, and every quote, model text and export cell came back with the
original values and no placeholder left. Sonnet 5.6 never altered a placeholder; Haiku 5.5 altered
16 % in free-text tasks that invite it, by dropping brackets; restoration now decodes those on an exact
match with the request (100 % of 219 uses in a second Haiku probe, from 81.7 %). Open: five-and-five runs and the 250-document run of the
[26 December evaluation](eval-2026-12-26-pseudonymisation.md), and the Bedrock provider for customer
data.
