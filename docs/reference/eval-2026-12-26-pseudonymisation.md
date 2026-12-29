---
status: draft
last_reviewed: 2026-12-29
---

# Masking before the model, evaluation of 26 December 2026

Change [add-pseudonymisation](../../openspec/changes/add-pseudonymisation/proposal.md), group 5, on
synthetic data only. Until every part below has passed, the product site says nothing about masking
([site claims](site-claims.md)); if it ever does, it names "direct identifiers", never "anonymous".

## Setup

- **Gold set** (`evaluation_masking.plant`, seed 1): 2,800 synthetic identifiers planted at recorded
  offsets in 700 copies of the three lab companies' passages: 1,000 person names (with particles,
  initials, bare and double surnames, upper case, a line break inside the value; names combined from
  lists no detector uses) and 300 each of e-mail, phone, IBAN (mod-97 valid, half in groups of four),
  BSN (11-proof valid), postcode with house number, and street with house number. The checks of
  `evaluation_masking.check` pass: spans in range, no overlaps, every BSN and IBAN valid.
- **Writer names** (task 1.2): the 13 people the writer already put in the lab documents, labelled
  once from the plans' profiles; 444 occurrences.
- **Held out**: `manufacturer`. The built-in never-mask list (`never-defaults-1`) and the recogniser
  settings were tuned on `saas-40` and `municipality` and frozen first.
- **Recogniser**: our own OpenAnonymiser Light instance in the cluster (image v1.3.0, spaCy
  `nl_core_news_lg` and GLiNER multi PII v1, CPU), entities PERSON and STREET_ADDRESS, language `nl`.
- A **span leak** is a gold identifier with any non-space character outside every placeholder. The
  masker is deterministic: one measurement, not five. Upper bounds are Wilson 95 %.

## Span leaks

Frozen configuration (patterns-1, never-defaults-1), measured first:

| Set | Person names | Every other type |
|---|---|---|
| tuning (saas-40, municipality) | 9 of 727 leaked (upper bound 2.3 %) | 0 of 1,337 |
| held out (manufacturer) | 3 of 273 (upper bound 3.2 %) | 0 of 463 (upper bound per type 4.6 to 5.4 %) |

Nine of the twelve leaked names were initials with a surname ("A.C. van Vos"), the rest a name split
by a line break or a first name that is also a word. After that measurement the pattern layer got a
rule for initials with a surname (patterns-2). **Measured after the held-out result, so not held-out
evidence:**

| Set | Person names | E-mail, phone, IBAN, BSN, postcode, street (300 each) |
|---|---|---|
| all three companies | 5 of 1,000 leaked (upper bound 1.2 %), all to the recogniser layer | 0 of 300 each (upper bound 1.3 % each) |
| held out only | 0 of 273 (upper bound 1.4 %) | 0 |

Writer names: 4 of 444 occurrences leaked.

## Over-masking

- On the planted texts, 252 recogniser PERSON spans and 19 ADDRESS spans covered no planted value and
  no writer name. Most are first names of the writer's people used alone (correct masks the gold does
  not count), role words not in the frozen list (`ICT-coördinator` 49, `HR-functionaris` 12,
  `productiemanager`) and words such as "Akkoord".
- On the unplanted framework sets (401 passages, 128,492 characters), the recogniser masked 384
  PERSON spans: mostly role and group words (`IT-auditor`, `proceseigenaar`, `cliënt`, `Managing
  Director`) and fictional organisation names (`Wolkenveld`). The patterns masked 6 e-mail
  addresses, all real addresses in the documents.
- Over-masking is what can change an audit answer; the side-by-side runs below measure that. A
  customer adds such words to the never-mask list.

## Time

The recogniser took 1.55 s per planted text (700 texts, about 600 characters each) and 457 s for the
401 framework passages (about 1.1 s per 1,000 characters) on one CPU. Spans are kept per text hash, so
a rescan asks only for changed text.

## Audit quality, masked against unmasked

Prompt versions: claims claims-2, summarize summarize-1, compare compare-4, triage triage-4, prepare prepare-1, select select-1.

One masked run per set (economy profile: Haiku reads, Sonnet judges; prompts of 25 December, model
answers not reused because masking changed almost every request), against the five unmasked runs of
[25 December](eval-2026-12-25-variance.md) on the same prompts and models. That is fewer runs than the
spec asks (five masked, five unmasked, on the same day): it is a first reading, not the test that would
let the site name masking. Agreement is the share of requirements with the same proposed state; the
interval is a bootstrap over requirements (2,000 draws) of masked-vs-unmasked minus unmasked-vs-unmasked
agreement.

| Set | Packs, thresholds masked | Requirements | Masked vs unmasked | Unmasked among themselves (lowest pair) | Difference, 95 % interval | Changed against five unanimous unmasked runs | Tokens |
|---|---|---|---|---|---|---|---|
| iso-cloud-privacy | ISO 27017, 27018, 27701: all pass | 36 | 0.911 | 0.944 (0.889) | -0.033 [-0.111, 0.022] | 27018 A.3.2 conform to minor | 486,201 |
| soc2 | SOC 2: pass | 18 | 0.922 | 0.889 (0.833) | +0.033 [0.000, 0.067] | none | 354,560 |
| bio104 | BIO 1.04: pass | 16 | 0.950 | 0.938 (0.875) | +0.012 [0.000, 0.038] | none | 390,378 |
| ensia | BIO2, DigiD, Suwinet: all pass | 25 | 0.960 | 1.000 (1.000) | -0.040 [-0.120, 0.000] | Suwinet 7.2.2.2 minor to interview | 411,565 |
| nen7510 | NEN 7510: pass | 17 | 0.988 | 0.976 (0.941) | +0.012 [0.000, 0.035] | none | 259,919 |
| lab company saas-40 (own standard) | (no thresholds) | 24 | 0.950 | 0.983 (0.958) | -0.033 | 11.3 major to interview | 307,041 |

- Every framework pack met its thresholds masked. Four of five sets are inside the unmasked band; ensia
  and saas-40 changed one requirement each that five unmasked runs agreed on, and saas-40's agreement is
  just under its lowest unmasked pair.
- **A requirement that turns on a masked word**: in ensia the recogniser masked "Suwinet" (a system
  name) as a person; the Suwinet requirement then lost its evidence and went to the interview. That is
  the over-masking the spec names; a never-mask entry fixes it, and the spec counts it as a failure
  until one does.
- Quote checks: requirements with a verified quote, masked against the unmasked runs: 28 against 28-29
  (iso-cloud-privacy), 14 against 15-16 (soc2), 13 against 13-14 (bio104), 19 against 20 (ensia), 17
  against 17 (nen7510). Quotes dropped by the checks per scan: 3, 0, 0, 1, 0 masked; 0 to 3 unmasked.
  No quote was dropped for cutting a placeholder.
- No request was refused by the guard in any run; no unknown reference in model text.
- **Tokens used for this evaluation: 2,209,664** (six scans, claude_cli under the operator's login,
  synthetic data). The other lab companies, the demo set with a model, and five masked runs per set
  were not run, to keep the token use down; the demo set runs masked against the gold answers in CI
  (`tests/test_masking_scan.py`: the same states and contradiction links as unmasked).

## In the cluster

On 26 December the dev instance (image sha-00262b0, our own recogniser instance) scanned the
demo set masked in a separate check workspace, through the API: 57 passages masked, the whole scan
91 s, 39 distinct values replaced (dictionary 12, patterns 1, recogniser 68 spans), no request
refused, the "what the model saw" view showed `[ORG-…]` where the document says "Noordwal", and the
stored quote was the original text. The check workspace was deleted afterwards.

## Verdict

The round trip through the Anthropic API (what left the host, placeholders in the answers, decoding in
quotes, model text and the export) is measured in [the evaluation of 29 December](eval-2026-12-29-masking-roundtrip.md).


Not yet enough for a site claim: the spec's five-and-five side-by-side runs, the 250-document cost
run (task 5.3) and the over-masking fix for system names are open. Direct identifiers of the planted
types are masked at the bounds above; person names leak at a measured rate (5 of 1,000 after
patterns-2, 3 of 273 in the frozen held-out measurement). Masking does not make documents anonymous.
