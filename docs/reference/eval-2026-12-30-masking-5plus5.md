---
status: current
last_reviewed: 2026-12-30
---

# Masking on against off, five runs each, 30 December 2026

Does masking before the model cost audit quality? Ten full scans of the demo set in the dev cluster,
five with masking on and five with it off, alternating (on 1, off 1, on 2, ... off 5) so that both
see the same API conditions. Numbers only; the runs' own numbers are in `eval/masking-5plus5/`
(`2026-12-30-<on|off>-<n>.json`, one per run, no text; `2026-12-30-calls.json`, attempts per role and
outcome, cost and time per scan). The site claims nothing from this page ([site claims](site-claims.md)).

## Setup

- **Where**: the dev cluster's worker (`theauditflow eval --runs 1 --masking on|off`, ten times), image
  `sha-8b5fa39`: the schema retry with the check's errors and the hyphenated-word rule for bare codes
  are in it. Each run has its own cache salt on its scan, so every run asked every request again (0
  cached calls in all ten).
- **Documents**: the demo set as the cluster reads it (Nextcloud half and Drive half, 15 documents
  read); requirements of two packs, 27 in all; gold and accepted states from `eval/demo/`.
- **Model**: `anthropic`, profile `economy` (Haiku 5.5 reads, summarises, compares, selects and
  prepares; Sonnet 5.6 judges), the same prompt versions in every run.
- **Masking on**: our own recogniser in the cluster, 38 placeholders per run; 0 unknown references, 0
  placeholders restored without a bracket, 0 requests refused by the guard, in every masked run.

## Results

Mean ± standard deviation over five runs, [min to max].

| Metric | Masking on | Masking off |
|---|---|---|
| Planted contradictions found (of 5) | 5.0 ± 0 [5 to 5] | 5.0 ± 0 [5 to 5] |
| Unexpected contradictions | 0.2 ± 0.45 [0 to 1] | 0.2 ± 0.45 [0 to 1] |
| Requirements within their accepted states (of 27) | 23.6 ± 0.55 [23 to 24] | 24.0 ± 0 [24 to 24] |
| Requirements equal to the gold state (of 27) | 18.6 ± 0.55 [18 to 19] | 19.0 ± 0 [19 to 19] |
| Conform on a must-not-be-conform requirement | 0 | 0 |
| Not assessed | 0 | 0 |
| Verified quotes per requirement | 2.14 ± 0.06 [2.07 to 2.19] | 2.04 ± 0.05 [1.96 to 2.07] |
| Claims: recall against gold | 0.978 ± 0.012 [0.972 to 1.0] | 0.956 ± 0.015 [0.944 to 0.972] |
| Claims: precision against gold | 0.400 ± 0.008 | 0.396 ± 0.018 |
| Claims listed | 93.6 ± 3.5 [89 to 98] | 91.4 ± 1.1 [90 to 93] |
| Requirements with the same state in all five runs | 26 of 27 | 27 of 27 |
| Pairwise state agreement between runs | 97.8 % | 100 % |
| Scans ending succeeded (not partial) | 5 of 5 | 5 of 5 |
| Model calls | 127.8 ± 3.0 | 129.0 ± 2.3 |
| Attempts that failed the schema check, then passed on the retry | 4.6 ± 2.1 [1 to 6] | 5.2 ± 2.5 [1 to 7] |
| Tokens | 445,820 ± 6,361 | 427,013 ± 2,962 |
| Cost at list price, USD | 0.316 ± 0.005 [0.311 to 0.322] | 0.302 ± 0.005 [0.294 to 0.309] |
| Time per scan, start to end, seconds | 205 ± 5.6 [198 to 212] | 198 ± 4.5 [194 to 203] |

Agreement of states between a masked and an unmasked run, over all 25 pairs: 98.5 %.

The one requirement that differs is ISO 27001 A.5.30: `unclear_interview` (its only accepted state) in
all five unmasked runs and in three masked runs, `minor` in the other two masked runs. Every other
requirement has the same state in all ten runs.

## The retry with the check's errors

Every one of the 49 attempts that failed the schema check (47 in preparation, 2 in a topic summary)
passed on its one retry, which now carries the check's errors: every run prepared 22 of 22 open
requirements and ended `succeeded`. In the first dev-cluster scan (the same day, image `sha-19b08a2`,
the retry without the errors) 2 of 22 preparation calls failed twice and the scan ended `partial`.

## Reading

- **On this set masking costs no quality that five runs can show.** Planted contradictions, unexpected
  contradictions, must-not-be-conform and not assessed are identical; claim recall and quotes per
  requirement are slightly higher with masking on. The only difference in states is one requirement
  in two of five masked runs, within the run-to-run spread seen before ([variance of 25
  December](eval-2026-12-25-variance.md)): two of five against none of five is not a difference five
  runs can tell from chance (Fisher's exact test, p = 0.44).
- **Masking costs about 5 % more**: 4 % more tokens (probably the placeholders' codes, which take more
  tokens than most of the values they replace), USD 0.014 per scan, and 7 seconds (the masking step).
- **What this does not show**: the demo set carries few identifiers (38 placeholders per run). The
  planted set of the [round trip](eval-2026-12-29-masking-roundtrip.md) is the harder test of what
  masking changes in the model's text; a larger set and the 250-document cost run are still to do.

Spend: USD 0.31 before the runs and USD 3.41 after (`theauditflow spend` in the worker), so the ten
runs cost USD 3.10 at list price.
