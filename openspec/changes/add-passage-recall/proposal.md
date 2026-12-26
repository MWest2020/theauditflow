# Add passage recall: measure what never reaches the judge, and a local pre-filter for large scans

## Why

A triage answer can be wrong because the model judged badly, or because the passage it needed never
reached it. Today we measure only the first. Two steps decide what triage sees:

1. `candidates`: when a scan has more passages than `TRIAGE_MAX_PASSAGES` (200), only the 200 with the
   most search-term hits go on. The score is a raw count of matching words: no weighting of rare
   words, no correction for passage length, so long passages are favoured.
2. `select_passages`: when more than `TRIAGE_SELECT_PASSAGES` (24) remain, the cheap model reads them in
   parts of about 120,000 characters and keeps at most 24, merged round-robin across parts, so each
   part contributes only its first few picks. A part that fails keeps its first candidates instead,
   which is recorded but is a recall loss.

The evaluation sets are small enough that step 1 never cuts, so its effect on a real customer folder
of hundreds or thousands of documents is unknown. Wordsworth found its search did not find a long
document by its own title once in 35 (recall 0.000 in the longest third) while the average looked
acceptable; only a breakdown by length showed it.

The published contextual-retrieval approach (a short context line per chunk, keyword and embedding
search combined, a wide pull reranked) maps onto this pipeline: step 2 already is the reranker. The
suspects are step 1's count and step 2's merge; the measurement says which, before anything is built.
The "read everything when it is small" advice is already the behaviour: below the cap every passage
goes to selection.

## What Changes

- **Gold passages per requirement** for the three lab companies, derived from the plan's facts and the
  writer's verified quotes, and for the framework sets from their gold evidence documents.
- **Passage recall measured** at each step: after `candidates`, after `select_passages`, and whether
  triage quoted it; broken down by document kind, document length third, passage position, number of
  selection parts and the gold passage's rank in its part; with the selection part failures counted.
  Step 1 is code and is measured first, without a model call.
- **A haystack test** for large scans: the lab companies' documents inside 250 and 1,000 documents, once
  among off-topic material and once among same-subject documents of other organisations, so step 1
  actually cuts.
- **A reference**: selection without the step 1 cut (every passage read by the cheap model, with a
  second selection round so that no part is discarded by the merge), as the "unfiltered" recall to
  compare against; run only where step 1 is shown to lose gold.
- **Only if the measurement shows step 1 loses passages:** an optional local hybrid pre-filter in its
  place, used only when a requirement's candidates exceed the cap: BM25 with length normalisation over
  each passage with a context line built by code (document name, heading path); local embeddings fused
  by reciprocal rank are added only if BM25 alone falls short. It is switched on by default only when
  its measured end recall equals the unfiltered reference within run-to-run variance and beats the
  current count. If the loss turns out to be in the round-robin merge rather than the cut, the fix is
  in step 2 instead.
- Small scans keep reading every passage (no cut, no pre-filter).

## Out of scope

- A context line written by a model per passage (it would send every passage to a model once more,
  against `add-pseudonymisation`, and costs tokens on every changed document); measured only if the
  code-built line is not enough.
- A vector database or any new datastore; vectors live in worker memory for one scan.
- Changing the select or triage prompts.
- Answering in the product's chat from search.

## Impact

- New: `eval/recall/` (gold passage builder, haystack builder), `src/theauditflow/evaluation_recall.py`
  or a section in `evaluation.py`, a notebook `05-recall.ipynb`; the sent passage keys (hashes, not
  text) in the scan record so recall can be computed from stored runs.
- Only after the measurement and a separate go: `src/theauditflow/analysis/prefilter.py`, an embedding
  service in the deployment, settings `TRIAGE_PREFILTER`.
- Docs: a recall report in `docs/reference/`, configuration, pricing cost model if the cap changes.
- Serves NFO-011 (chunking and context), FO-014 (triage per requirement), FO-015 (the quote the
  finding rests on), FO-023 (tokens per scan).
