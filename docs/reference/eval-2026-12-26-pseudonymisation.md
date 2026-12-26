---
status: draft
last_reviewed: 2026-12-26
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

In progress.
