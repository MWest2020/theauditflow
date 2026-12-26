---
status: current
last_reviewed: 2026-12-26
---

# Passage recall, 26 December 2026: step 1 measured without a model call

Change [add-passage-recall](../../openspec/changes/add-passage-recall/proposal.md), groups 1 and 2 as far
as they need no model call. Reproduce with `uv run python -m theauditflow.evaluation_recall` (about one
minute, no tokens). Tokens used for this report: **0**.

What was measured: for each requirement with a gold passage (lab companies, built by code from the
plans' facts and the writer's verified quotes) or gold documents (framework sets, document level, never
mixed with passage recall), whether it survives step 1 (`candidates`, the cut to
`TRIAGE_MAX_PASSAGES`), on the sets as they are and inside haystacks of 250 and 1,000 documents. The
triage column uses the verified quotes of the five lab runs of 25 December. No lab quote was split over
two passages.

BM25 uses `k1` 1.2 and `b` 0.75. Bias, stated before the numbers: the facts were written with the requirement in mind, which flatters
step 1; the off-topic distractors are generated English filler, and the Nordkade requirement text (the
query) is English while two of the three companies write Dutch.

## Step 1 (`candidates`) on the sets as they are

| Set | Level | Passages | Cut applies | Requirements with gold | Found after step 1 |
|---|---|---|---|---|---|
| saas-40 | passage | 81 | no | 19 | 19/19 |
| municipality | passage | 91 | no | 21 | 21/21 |
| manufacturer | passage | 66 | no | 17 | 17/17 |
| bio104 | document | 80 | no | 13 | 13/13 |
| ensia | document | 80 | no | 18 | 18/18 |
| iso-cloud-privacy | document | 95 | no | 27 | 27/27 |
| nen7510 | document | 62 | no | 15 | 15/15 |
| soc2 | document | 84 | no | 14 | 14/14 |

## Step 1 inside haystacks (no model call)

Seed 1, cap `TRIAGE_MAX_PASSAGES=200`. Length third and position are of the gold passage's document (0 shortest or first, 2 longest or last).

| Company | Haystack | Documents | Passages | Found, count | Length 0 / 1 / 2 | Position 0 / 1 / 2 | Found, BM25 |
|---|---|---|---|---|---|---|---|
| saas-40 | off_topic | 250 | 343 | 15/19 | 3/6 (n<10) / 9/9 (n<10) / 3/4 (n<10) | 2/2 (n<10) / 7/11 / 6/6 (n<10) | 18/19 |
| saas-40 | off_topic | 1000 | 1154 | 13/19 | 3/6 (n<10) / 9/9 (n<10) / 1/4 (n<10) | 2/2 (n<10) / 6/11 / 5/6 (n<10) | 18/19 |
| saas-40 | same_subject | 250 | 2367 | 19/19 | 6/6 (n<10) / 9/9 (n<10) / 4/4 (n<10) | 2/2 (n<10) / 11/11 / 6/6 (n<10) | 19/19 |
| saas-40 | same_subject | 1000 | 9446 | 17/19 | 6/6 (n<10) / 8/9 (n<10) / 3/4 (n<10) | 2/2 (n<10) / 10/11 / 5/6 (n<10) | 18/19 |
| municipality | off_topic | 250 | 356 | 6/21 | 3/7 (n<10) / 0/5 (n<10) / 3/9 (n<10) | 2/3 (n<10) / 3/10 / 1/8 (n<10) | 7/21 |
| municipality | off_topic | 1000 | 1172 | 3/21 | 1/7 (n<10) / 0/5 (n<10) / 2/9 (n<10) | 2/3 (n<10) / 1/10 / 0/8 (n<10) | 7/21 |
| municipality | same_subject | 250 | 2363 | 2/21 | 2/7 (n<10) / 0/5 (n<10) / 0/9 (n<10) | 1/3 (n<10) / 1/10 / 0/8 (n<10) | 1/21 |
| municipality | same_subject | 1000 | 9435 | 0/21 | 0/7 (n<10) / 0/5 (n<10) / 0/9 (n<10) | 0/3 (n<10) / 0/10 / 0/8 (n<10) | 0/21 |
| manufacturer | off_topic | 250 | 332 | 5/17 | 0/5 (n<10) / 2/6 (n<10) / 3/6 (n<10) | 1/5 (n<10) / 3/8 (n<10) / 1/4 (n<10) | 3/17 |
| manufacturer | off_topic | 1000 | 1151 | 1/17 | 0/5 (n<10) / 1/6 (n<10) / 0/6 (n<10) | 0/5 (n<10) / 1/8 (n<10) / 0/4 (n<10) | 3/17 |
| manufacturer | same_subject | 250 | 2382 | 1/17 | 0/5 (n<10) / 1/6 (n<10) / 0/6 (n<10) | 1/5 (n<10) / 0/8 (n<10) / 0/4 (n<10) | 0/17 |
| manufacturer | same_subject | 1000 | 9565 | 0/17 | 0/5 (n<10) / 0/6 (n<10) / 0/6 (n<10) | 0/5 (n<10) / 0/8 (n<10) / 0/4 (n<10) | 0/17 |

## Triage quoted a gold passage (stored lab runs of 25 December, no model call)

| Company | Runs | Requirements with gold | Quoted a gold passage, per run |
|---|---|---|---|
| saas-40 | 5 | 19 | 18, 18, 18, 18, 18 |
| municipality | 5 | 21 | 21, 20, 19, 20, 21 |
| manufacturer | 5 | 17 | 17, 17, 17, 17, 17 |


## What it says

- **On the evaluation sets the cut never applies** (at most 95 passages against a cap of 200), so
  every gold passage reaches selection, as the proposal expected.
- **Once the cut applies, step 1 loses gold passages, badly.** With 1,000 documents it keeps 13 of 19
  for the English company and 0 to 3 of 17 to 21 for the two Dutch companies; even 250 documents of
  English filler push most Dutch gold passages out. The score is a raw count of query words of four
  letters or more: no weighting of rare words, no length correction, so a long passage full of common
  English words ("that", "with", "shall") beats a short Dutch passage that answers the requirement.
- **So the loss is in the cut, not only in the merge.** By the change's own rule this opened group 3.
  A BM25 pre-filter with a code-built context line (`TRIAGE_PREFILTER=bm25`, `analysis/prefilter.py`)
  is built and measured here the same way: it keeps 18 of 19 for the English company at both sizes
  (count: 13 to 15 off-topic), but barely helps the Dutch companies (0 to 7 of 17 to 21). Their query
  is the English text of the Nordkade standard against Dutch documents; no word-based search bridges
  that. That is the case the change keeps for local multilingual embeddings (task 3.2), not built.
- **The default stays `count`.** The spec changes it only on end recall over five model runs per
  haystack size, which this report does not have.
- **Triage quoted a gold passage** for 18 of 19, 19 to 21 of 21 and 17 of 17 requirements per run on
  the sets as they are: selection and triage find the passage when step 1 lets it through.

## Not measured yet

- Step 2 and triage inside the haystacks (task 2.3): that needs full scans of 250 and 1,000 documents
  with a model, five runs each, and the unfiltered reference only where step 1 loses gold. Scans now
  store the passage keys after each step (`proposal.trace`), so these runs can be counted from the
  database without another call.
- Rank of the gold passage within its selection part: computed from `proposal.trace` by
  `evaluation_recall.from_trace`; the runs of 25 December predate the trace.
