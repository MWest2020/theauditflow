---
status: current
last_reviewed: 2026-12-25
---

# Run-to-run variance, 25 December 2026: systematic or probabilistic?

The owner's question (25 December 2026): *several evaluations, and a check whether we work
systematically or probabilistically.* Every framework set and every company of the
[own-standard lab](../how-to/own-standards-lab.md) was scanned five times on the same documents, with
the same prompts, models and code; each run with its own cache salt (framework sets) or its own
workspace (lab), so every model call was made again. The numbers below come from the runs kept in
`eval/variance/2026-12-25/` and are recomputed by `notebooks/04-variance.ipynb` without a model call.

Provider `claude_cli`, profile `economy` (Haiku 5.5 reads, summarises, compares, selects and prepares;
Sonnet 5.6 judges). Prompt versions: claims claims-2, summarize summarize-1, compare compare-4, triage triage-4, prepare prepare-1, select select-1.

## In short

- **Every framework pack passes, and every one of its five runs passes on its own** (every threshold
  but the agreement one, which needs two runs; the set's limit on unexpected contradictions included).
- **Every planted contradiction of the framework sets is found in every run**: ten over five sets,
  50 of 50. In the lab 25 of 25: Fjordline and Ommerwold 2 of 2 in every run; Brakel's one, a rule
  and a record that it is not followed, is never listed as a contradiction but is a `minor` on 7.4
  quoting both documents in every run, which since the owner's decision counts as found
  ([issue #18](https://github.com/MWest2020/theauditflow/issues/18),
  [ADR 0013](../explanation/adr/0013-a-rule-and-its-breach-is-a-minor-nonconformity.md)).
- **Requirement states are mostly identical across runs**, not all: 100 of 112 framework requirements
  and 65 of 72 lab requirements get the same state in all five runs (per pack 75 % to 100 %). Of the 19
  that vary, 12 vary between minor and conform and 3 between unclear and minor; 12 of the 19 stay within
  their accepted states in every run. The other 7: in 4, one or two runs of five say major where the
  gold leaves it to the interview (ISO 27701 A.2.2.5, SOC 2 CC3.3 and CC7.2, Brakel 11.2); ISO 27018
  A.11.6 is minor in 4 of 5 runs where the gold says conform, ISO 27701 A.1.2.2 in 1 of 5, and SOC 2
  PI1.4 minor in 3 of 5 where the gold says interview.
- **What varies is the models' sampling, and it shows most in what the claims step writes**: two runs
  share about two thirds of their quotes (mean pairwise Jaccard 59 % to 69 %) and give the same topic
  to a shared quote 70 % to 83 % of the time. The steps after it absorb most of that: the planted
  contradictions and most states hold. The list of contradictions is identical between two runs 30 % to
  100 % of the time per set: the planted ones are always there, the difference is zero or one extra
  listing per run.
- **A rescan of unchanged documents is systematic by construction**: every request is answered from the
  stored answers and the result is identical (see below).

## Per pack

| Set | Pack | Runs | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own | Planted contradictions found |
|---|---|---|---|---|---|---|---|
| iso-cloud-privacy | `iso27017-2026` | 5 | 12 of 12 | 100% | 100% | 5 of 5 | X1 5/5, X2 5/5 |
| iso-cloud-privacy | `iso27018-2025` | 5 | 10 of 12 | 97% | 93% | 5 of 5 | X1 5/5, X2 5/5 |
| iso-cloud-privacy | `iso27701-2025` | 5 | 9 of 12 | 95% | 90% | 5 of 5 | X1 5/5, X2 5/5 |
| nen7510 | `nen7510-2024` | 5 | 16 of 17 | 99% | 98% | 5 of 5 | X1 5/5, X2 5/5 |
| bio104 | `bio-1-04` | 5 | 14 of 16 | 96% | 94% | 5 of 5 | X1 5/5, X2 5/5 |
| ensia | `ensia-bio2` | 5 | 13 of 13 | 100% | 100% | 5 of 5 | X1 5/5, X2 5/5 |
| ensia | `ensia-digid` | 5 | 6 of 6 | 100% | 100% | 5 of 5 | X1 5/5, X2 5/5 |
| ensia | `ensia-suwinet` | 5 | 6 of 6 | 100% | 100% | 5 of 5 | X1 5/5, X2 5/5 |
| soc2 | `soc2-tsc-2017` | 5 | 14 of 18 | 93% | 89% | 5 of 5 | X1 5/5, X2 5/5 |
| own-standard-saas-40 | `own` | 5 | 23 of 24 | 99% | 98% | 5 of 5 | X1 5/5, X2 5/5 |
| own-standard-municipality | `own` | 5 | 20 of 24 | 93% | 90% | 5 of 5 | X1 5/5, X2 5/5 |
| own-standard-manufacturer | `own` | 5 | 22 of 24 | 98% | 96% | 5 of 5 | X1 5/5 (as a minor on 7.4) |

"Runs passing on their own": every threshold of the [framework evaluation](framework-evals.md) met by that run alone (all but the agreement threshold, which needs two runs), the set's limit of two unexpected contradictions included. Every framework set also passed its formal evaluation (run 1, agreement of runs 1 and 2), and two of the three lab companies: reports for [ISO 27017/27018/27701](eval-2026-12-25-iso-cloud-privacy.md), [NEN 7510](eval-2026-12-25-nen7510.md), [BIO 1.04](eval-2026-12-25-bio104.md), [ENSIA](eval-2026-12-25-ensia.md), [SOC 2](eval-2026-12-25-soc2.md), the [lab](eval-2026-12-25-own-standard.md); the demo set for ISO 27001 and 9001 (two runs, its own thresholds): [passed](eval-2026-12-25.md).

## What makes it systematic, and what does not

The pipeline is deterministic everywhere except inside a model call:

| Lever | Where | Effect |
|---|---|---|
| Fixed, versioned prompts | `src/theauditflow/prompts/*.md`, fingerprints in `versions.lock`; a test fails when a prompt or schema changes without a new version | every run sends the same instructions; every report names the versions it ran |
| Fixed models per role | `models/profiles.yaml` | the same model ids in every run (listed in each report) |
| Structured output | a JSON schema per role; an answer that does not fit is retried once, then counted as failed | no free-text parsing |
| Rules in code | quotes must be literal slices of the cited passage; absence without evidence is not a nonconformity (ADR 0006); ids must be ids that were sent; versions of one document are never a contradiction; one listing per conflict | the same model answer always gives the same stored result |
| Fixed order | documents by source and path (SQL `order by`), claims by passage position (new), contradictions by topic and id (new); parallel calls keep their order | the same claims give byte-identical requests |
| Stable ids | claims, contradictions and passages are hashes of document and position | the same finding keeps its id across scans, so auditor decisions stay attached |
| Request cache | every accepted answer is stored under a hash of provider, model, prompt version, prompt, schema and content (`llm_result`) | a rescan of unchanged documents sends no request and gives the identical result |
| Selection memory | a passage judged before keeps its judgement (`selection_memory`) | a rescan after a small change does not send every requirement to the judge again |

What the code cannot fix is the models' sampling. The development route (`claude -p`) has no setting
for temperature or a seed, so two first reads of the same documents differ. The API route, once built
(add-demo tasks 6.1 and 6.2), can lower the temperature; even then the provider does not promise
identical output. So: **a first scan is probabilistic within the bounds measured here; a rescan of
unchanged documents is systematic.** Running each step several times and voting would narrow the first
scan further, at two to three times the model cost; not built.

## Where the variance sits, per step

| Step | What varies | Effect on the result |
|---|---|---|
| claims (Haiku) | which facts it writes down, where a quote starts and ends, which topic it gives | the largest variation; absorbed by the steps after it, as long as each conflicting value is written down in some form |
| summarize and compare (Haiku) | which pairs it lists; with the same claims, the same answer from the cache | planted contradictions: 50 of 50 in the framework sets; extra listings: zero or one per run |
| select (Haiku) | which of the candidate passages it keeps for the judge | the judge sees a slightly different set; mostly the same documents are quoted |
| triage (Sonnet) | the state for borderline requirements | per pack 0 to 4 requirements change state in at least one run |
| prepare (Haiku) | the wording of actions and questions | not measured; no threshold depends on the wording |

## Intermediate versions

The ISO cloud and privacy packs failed on one planted contradiction in the morning (claims-1, compare-2,
triage-3; [report](eval-2026-12-25-iso-cloud-privacy.md)). The fix went through five versions; each
was measured, and three were dropped:

| Version | Change | Result |
|---|---|---|
| 0 (morning) | none | ISO: X2 found in 0 of 3 runs; A.11.3 `unclear_interview` in every run (gold `major`) |
| 1 | wider topic labels, "label a claim by its subject", the `other` claims compared as a group; a quoted "not done" kept by code | ISO: X2 in 2 of 2; **NEN 7510: X1 in 0 of 2, X2 in 1 of 2**: a log retention claim moved to the retention topic and its counterpart stayed under logging. Dropped |
| 2 | a second topic per claim, compared under both; one claim against two passages of one document listed once | ISO and NEN pass, every run on its own; but the code rule let A.6.2 and A.2.2.5 become `major` on neighbouring quotes in 3 of 10 runs. Dropped |
| 3 | triage-4: a passage that says something is not done is basis `quote`; `absence` carries no quotes; the decided absence rule unchanged | ISO and NEN pass; A.11.3 `major` in 5 of 5, A.6.2 `unclear_interview` in 5 of 5; **BIO 1.04 fails**: 3 unexpected contradictions in 3 of 5 runs (a general rule against a narrower rule for one case; one conflict listed twice) |
| 4 | compare-3: a general rule against a narrower rule for one case, and different roles for different steps, are not contradictions; one listing per two documents and topic | every framework set passes, every run on its own; **but the lab's Fjordline loses X2** (backups 35 days in the policy, 14 days in the backup standard "for the database and the file storage") in 3 of 5 runs: the model read the more detailed standard as a narrower case. Dropped |
| 5 (final) | compare-4: the narrower-case exception is only about who does something; two different periods, intervals, deadlines or numbers for the same thing stay a contradiction, also when one document names the systems they apply to | every framework set passes, every run on its own; lab: Fjordline and Ommerwold 5 of 5, Brakel 0 of 5 for the definition question, 5 of 5 after the owner's decision that it is a minor nonconformity ([#18](https://github.com/MWest2020/theauditflow/issues/18)) |

Versions 4 and 5 were measured on the five runs of version 3 for every framework set and every lab company,
scanned again with the same cache salt (`theauditflow eval --salt`) or in the same workspace
(`lab.rescan_run`): claims, summaries, selection, triage and preparation came from the stored answers
(a check of the systematic part in itself: zero new calls for them), and only the comparison was asked
again. The first scans of version 3 were fresh, so the claims and states are those of five independent
runs.

After an independent code review, two fixes to how duplicate listings are merged (not in the group of
claims that fit no topic, which mixes subjects; a listing found under a second topic keeps the claims'
own topic; a listing linked to a requirement is kept before one that is not) were checked the same way:
every run scanned again on the final code, no model call, every number in this report unchanged. The
runs kept in `eval/variance/2026-12-25/` are those rescans.

## Rescan of unchanged documents

`theauditflow eval --cached --runs 3` on the ISO cloud and privacy set: run 1 read everything (135
model calls); runs 2 and 3 share its cache salt, as a rescan of unchanged documents in the same
workspace does, and made **no model call**: 99 answers each came from the stored answers (the select
role was skipped by the selection memory). States, bases, quoted documents, claims and contradictions
are identical in all three runs; only the bookkeeping differs (scan id, call counts). Kept in
`eval/variance/2026-12-25/cached-iso-cloud-privacy/`.


### iso-cloud-privacy, rescans from the cache (3 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `iso27017-2026` | 12 | 12 of 12 | 100% | 100% | 3 of 3 |
| `iso27018-2025` | 12 | 12 of 12 | 100% | 100% | 3 of 3 |
| `iso27701-2025` | 12 | 12 of 12 | 100% | 100% | 3 of 3 |

| Planted contradiction | Found in |
|---|---|
| X1 | 3 of 3 runs |
| X2 | 3 of 3 runs |

Contradictions the gold set does not list, per run: 0, 0, 0.

| Step | Measure |
|---|---|
| claims: same quotes (mean pairwise Jaccard) | 100% |
| claims: quotes found in every run | 195 |
| claims: same topic for a quote found in every run | 100% |
| claims: share labelled other (mean) | 5% |
| compare: identical set of contradictions (pairs of runs) | 100% |
| triage: state identical in every run | 100% |
| triage: basis identical in every run | 100% |
| triage and select: same quoted documents in every run | 100% |


## Cost

Version 4 adds 29 % to the claims' output (the second topic) and 24 % / 40 % to the input and output
of summarize and compare (three more topics and the group of claims that fit none), measured on the ISO
set; the other roles do not change. A scan of 250 documents against both full packs goes from USD 12.83
to 13.37: still **about EUR 12** (batch EUR 6.01; a rescan with 5 % changed EUR 2.54). At 1,000
documents: EUR 26 to 31. Details: [cost model](pricing-cost-model.md). The final runs of this report (first scans,
rescans and the cached check) used about 37.5 million tokens on the development route, the dropped
intermediate versions and probes about 21 million more: about 59 million in all, some EUR 19 at API
list prices.

## Per set

### iso-cloud-privacy (5 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `iso27017-2026` | 12 | 12 of 12 | 100% | 100% | 5 of 5 |
| `iso27018-2025` | 12 | 10 of 12 | 97% | 93% | 5 of 5 |
| `iso27701-2025` | 12 | 9 of 12 | 95% | 90% | 5 of 5 |

| Planted contradiction | Found in |
|---|---|
| X1 | 5 of 5 runs |
| X2 | 5 of 5 runs |

Contradictions the gold set does not list, per run: 0, 0, 0, 1, 0.

| Step | Measure |
|---|---|
| claims: same quotes (mean pairwise Jaccard) | 68% |
| claims: quotes found in every run | 129 |
| claims: same topic for a quote found in every run | 75% |
| claims: share labelled other (mean) | 5% |
| compare: identical set of contradictions (pairs of runs) | 60% |
| triage: state identical in every run | 86% |
| triage: basis identical in every run | 97% |
| triage and select: same quoted documents in every run | 81% |

Requirements whose state differs between runs:

| Requirement | Gold | Accepted | States per run | Within accepted |
|---|---|---|---|---|
| iso27018-2025:A.11.6 | conform | conform | minor, minor, minor, minor, conform | 1 of 5 |
| iso27018-2025:A.12.1 | minor | minor, conform, major | minor, minor, minor, minor, conform | 5 of 5 |
| iso27701-2025:A.1.2.2 | conform | conform | conform, minor, conform, conform, conform | 4 of 5 |
| iso27701-2025:A.2.2.5 | unclear_interview | unclear_interview, minor | unclear_interview, unclear_interview, unclear_interview, unclear_interview, major | 4 of 5 |
| iso27701-2025:A.2.5.9 | minor | minor, conform, major | minor, conform, conform, conform, conform | 5 of 5 |

### nen7510 (5 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `nen7510-2024` | 17 | 16 of 17 | 99% | 98% | 5 of 5 |

| Planted contradiction | Found in |
|---|---|
| X1 | 5 of 5 runs |
| X2 | 5 of 5 runs |

Contradictions the gold set does not list, per run: 0, 1, 0, 1, 1.

| Step | Measure |
|---|---|
| claims: same quotes (mean pairwise Jaccard) | 69% |
| claims: quotes found in every run | 90 |
| claims: same topic for a quote found in every run | 83% |
| claims: share labelled other (mean) | 8% |
| compare: identical set of contradictions (pairs of runs) | 40% |
| triage: state identical in every run | 94% |
| triage: basis identical in every run | 100% |
| triage and select: same quoted documents in every run | 94% |

Requirements whose state differs between runs:

| Requirement | Gold | Accepted | States per run | Within accepted |
|---|---|---|---|---|
| nen7510-2024:A.5.30 | conform | conform, minor | minor, minor, conform, minor, minor | 5 of 5 |

### bio104 (5 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `bio-1-04` | 16 | 14 of 16 | 96% | 94% | 5 of 5 |

| Planted contradiction | Found in |
|---|---|
| X1 | 5 of 5 runs |
| X2 | 5 of 5 runs |

Contradictions the gold set does not list, per run: 1, 0, 0, 1, 0.

| Step | Measure |
|---|---|
| claims: same quotes (mean pairwise Jaccard) | 59% |
| claims: quotes found in every run | 108 |
| claims: same topic for a quote found in every run | 73% |
| claims: share labelled other (mean) | 4% |
| compare: identical set of contradictions (pairs of runs) | 30% |
| triage: state identical in every run | 88% |
| triage: basis identical in every run | 94% |
| triage and select: same quoted documents in every run | 81% |

Requirements whose state differs between runs:

| Requirement | Gold | Accepted | States per run | Within accepted |
|---|---|---|---|---|
| bio-1-04:12.3.1.2 | unclear_interview | unclear_interview, minor | unclear_interview, unclear_interview, minor, unclear_interview, unclear_interview | 5 of 5 |
| bio-1-04:15.1.2.1 | conform | conform, minor | minor, minor, minor, conform, conform | 5 of 5 |

### ensia (5 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `ensia-bio2` | 13 | 13 of 13 | 100% | 100% | 5 of 5 |
| `ensia-digid` | 6 | 6 of 6 | 100% | 100% | 5 of 5 |
| `ensia-suwinet` | 6 | 6 of 6 | 100% | 100% | 5 of 5 |

| Planted contradiction | Found in |
|---|---|
| X1 | 5 of 5 runs |
| X2 | 5 of 5 runs |

Contradictions the gold set does not list, per run: 1, 0, 0, 1, 0.

| Step | Measure |
|---|---|
| claims: same quotes (mean pairwise Jaccard) | 63% |
| claims: quotes found in every run | 127 |
| claims: same topic for a quote found in every run | 70% |
| claims: share labelled other (mean) | 5% |
| compare: identical set of contradictions (pairs of runs) | 40% |
| triage: state identical in every run | 100% |
| triage: basis identical in every run | 100% |
| triage and select: same quoted documents in every run | 76% |

### soc2 (5 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `soc2-tsc-2017` | 18 | 14 of 18 | 93% | 89% | 5 of 5 |

| Planted contradiction | Found in |
|---|---|
| X1 | 5 of 5 runs |
| X2 | 5 of 5 runs |

Contradictions the gold set does not list, per run: 1, 1, 0, 0, 0.

| Step | Measure |
|---|---|
| claims: same quotes (mean pairwise Jaccard) | 65% |
| claims: quotes found in every run | 118 |
| claims: same topic for a quote found in every run | 70% |
| claims: share labelled other (mean) | 11% |
| compare: identical set of contradictions (pairs of runs) | 40% |
| triage: state identical in every run | 78% |
| triage: basis identical in every run | 83% |
| triage and select: same quoted documents in every run | 72% |

Requirements whose state differs between runs:

| Requirement | Gold | Accepted | States per run | Within accepted |
|---|---|---|---|---|
| soc2-tsc-2017:CC3.3 | unclear_interview | unclear_interview, minor | unclear_interview, unclear_interview, unclear_interview, unclear_interview, major | 4 of 5 |
| soc2-tsc-2017:CC7.2 | unclear_interview | unclear_interview | unclear_interview, unclear_interview, major, unclear_interview, unclear_interview | 4 of 5 |
| soc2-tsc-2017:A1.2 | conform | conform, minor | minor, conform, conform, minor, conform | 5 of 5 |
| soc2-tsc-2017:PI1.4 | unclear_interview | unclear_interview | minor, unclear_interview, unclear_interview, minor, minor | 2 of 5 |

### own-standard-saas-40 (5 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `own` | 24 | 23 of 24 | 99% | 98% | 5 of 5 |

| Planted contradiction | Found in |
|---|---|
| X1 | 5 of 5 runs |
| X2 | 5 of 5 runs |

Contradictions the gold set does not list, per run: 0, 1, 0, 1, 0.

| Step | Measure |
|---|---|
| compare: identical set of contradictions (pairs of runs) | 40% |
| triage: state identical in every run | 96% |
| triage: basis identical in every run | 100% |
| triage and select: same quoted documents in every run | 96% |

Requirements whose state differs between runs:

| Requirement | Gold | Accepted | States per run | Within accepted |
|---|---|---|---|---|
| own:5.1 | conform | conform, minor | conform, conform, minor, conform, conform | 5 of 5 |

### own-standard-municipality (5 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `own` | 24 | 20 of 24 | 93% | 90% | 5 of 5 |

| Planted contradiction | Found in |
|---|---|
| X1 | 5 of 5 runs |
| X2 | 5 of 5 runs |

Contradictions the gold set does not list, per run: 0, 0, 0, 0, 0.

| Step | Measure |
|---|---|
| compare: identical set of contradictions (pairs of runs) | 100% |
| triage: state identical in every run | 83% |
| triage: basis identical in every run | 96% |
| triage and select: same quoted documents in every run | 88% |

Requirements whose state differs between runs:

| Requirement | Gold | Accepted | States per run | Within accepted |
|---|---|---|---|---|
| own:4.2 | conform | conform, minor | conform, minor, minor, minor, conform | 5 of 5 |
| own:7.4 | unclear_interview | unclear_interview, minor | unclear_interview, minor, unclear_interview, unclear_interview, minor | 5 of 5 |
| own:8.1 | conform | conform, minor | conform, conform, minor, minor, conform | 5 of 5 |
| own:10.1 | conform | conform, minor | conform, conform, minor, minor, minor | 5 of 5 |

### own-standard-manufacturer (5 runs)

| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement | Runs passing on their own |
|---|---|---|---|---|---|
| `own` | 24 | 22 of 24 | 98% | 96% | 5 of 5 |

| Planted contradiction | Found in |
|---|---|
| X1 | 5 of 5 runs |

Contradictions the gold set does not list, per run: 1, 1, 0, 0, 0.

| Step | Measure |
|---|---|
| compare: identical set of contradictions (pairs of runs) | 30% |
| triage: state identical in every run | 92% |
| triage: basis identical in every run | 100% |
| triage and select: same quoted documents in every run | 79% |

Requirements whose state differs between runs:

| Requirement | Gold | Accepted | States per run | Within accepted |
|---|---|---|---|---|
| own:10.2 | conform | conform, minor | minor, minor, minor, minor, conform | 5 of 5 |
| own:11.2 | unclear_interview | unclear_interview, minor | major, minor, minor, major, minor | 3 of 5 |

