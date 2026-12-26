# Design: passage recall and a local pre-filter

## Context

`analysis/pipeline.py`: `candidates` (step 1, no model), `select_with_memory` and `select_passages`
(step 2, the select role, cached per passage), `triage_requirement` (step 3). Passages are at most
6,000 characters and follow document structure.

Two properties of step 2 matter for recall. Parts are filled by a hash of the document id, so their
sizes vary around the 120,000-character target. The parts' picks are merged round-robin and cut at 24:
with the cap of 200 candidates there are at most ten parts, so each part keeps only its first two or
three picks; a gold passage a part ranks fourth is dropped while a weaker second pick of another part
stays. Without the cap there can be more than 24 parts, and then every part after the 24th contributes
nothing at all. Both are measured (the rank of the gold passage in its part, the size of each part),
and the second is why the unfiltered reference below needs a second selection round. The lab companies have 9 to 12 documents and 24
requirements; the framework sets are of similar size; the real-size synthetic set has 60 documents of
2,700 to 9,000 tokens.

## Decisions

### Gold passages

- **Lab companies.** Each requirement in a plan lists facts with their document; the writer returned a
  literal quote per fact, checked in the text (`writer-log.json`). A gold passage is a passage of that
  document that contains the quote after normalisation; a quote split over two passages makes both
  gold, and either counts as found. A requirement without facts (interview only) has no gold passage
  and is reported apart.
- **Framework sets.** `expected.yaml` names gold evidence documents per requirement, not passages.
  Recall there is at document level: did at least one passage of a gold document reach the step. It is
  reported as such, never mixed with passage recall.
- A fact quote split over two passages cannot be quoted whole under ADR 0005; such requirements are
  reported apart and left out of the main recall figure.
- Bias, stated before any number: the facts were written by hand with the requirement in mind and the
  writer turned them into text, so the gold text may share words with our search terms more than a
  customer's document would. That flatters step 1 and BM25. The framework sets and the off-topic
  haystack give a second view.
- Gold is built by code from files already in the repository; no new labelling, no model.

### What is counted

For each requirement with gold, per step: found (at least one gold passage present) or missed, and the
share of gold passages present. Reported overall and by document kind (policy, procedure, register,
minutes, report, plan, as the lab plans state it; for evaluation only, the product does not know a
document's kind), by document length third, by the gold passage's position (first, middle, last third
of its document), by the number of selection parts, and by the gold passage's rank within its part.
Selection part failures and the passages kept because of them are counted separately. Triage: whether
a verified quote came from a gold passage. Cells with fewer than ten requirements are shown, not
concluded from.

The scan record gets, per requirement, the keys of the passages after each step (`passage_key`
hashes). That makes recall computable from stored runs without new model calls, and holds no text.

### Haystack

The lab documents are mixed with distractors until the scan holds 250 and 1,000 documents, in two
kinds, reported apart:

- **Off-topic bulk**, closer to a real intranet: the real-size set and generated material on other
  subjects (minutes, project notes, HR and facility texts), so the cut has to find the needle among
  documents that do not compete for it.
- **Same-subject stress**: the other lab companies' and the framework sets' documents with their names
  changed. They hold passages that would answer the requirement for another organisation, so they test
  the cut at its hardest, and a select role that keeps one of them is not wrong about the subject.

The haystack for a company excludes documents of the same company. Built by a script, deterministic,
seeded.

### Order of measurement: free first

Step 1 is code. Its recall on both haystacks and both sizes is computed without a model call, first.
Only then are model runs spent: step 2 under the current cap (five runs per haystack), and the
unfiltered reference where step 1 is shown to lose gold.

### Reference: unfiltered

With `TRIAGE_MAX_PASSAGES` set above the passage count, every passage goes to the select role. With
more than 24 parts the round-robin merge would discard whole parts, so for the reference the merged
picks are selected once more by the same role until at most 24 remain (an evaluation setting, not
the product default). That is the most this design can find, and the recall a pre-filter must keep.
Its token cost at 1,000 documents is high; it is run at 250 and 1,000 documents, five runs each, on the
synthetic data route, and only where step 1 loses gold.

### The pre-filter, if the numbers ask for it

Replaces the count in `candidates` only when a requirement's candidates exceed the cap; below it
nothing changes.

- **Context line by code**: `document: <name>; section: <heading path>`, put in front of the passage
  for both searches (not in what the model receives, which is unchanged). No document kind: a customer
  folder does not state it.
- **BM25** over passages with the context line, with length normalisation (`k1`, `b` fixed in
  configuration), query from the requirement's search terms, label and question.
- **In two stages.** BM25 with the context line alone first. Embeddings are added only if BM25 alone
  does not meet the rule below.
- **Embeddings** from a local multilingual model (Wordsworth uses `bge-m3` locally, Dutch and English),
  served by our own instance in the product's namespace, no egress. Vectors per passage in worker
  memory for the scan; a cache per passage hash and model version, held in memory only, because a
  vector is derived from document text. A failed embedding is an error, never a zero vector
  (Wordsworth's rule); the requirement then falls back visibly to the BM25 list, recorded per
  requirement.
- **Fusion** by reciprocal rank of the two lists; the top `TRIAGE_MAX_PASSAGES` go to selection, as now.
- With masking (`add-pseudonymisation`) the query (including a customer's own requirement text) and
  the passages are both original text: the search is local, and the select role still receives masked
  passages. A masked query against unmasked passages would never match a customer term.

### When it is switched on

The default stays the current count until a report shows, on both haystack sizes and over five runs:

1. end recall (after selection) of the pre-filter within the run-to-run variance of the unfiltered
   reference, and not below it on any length third by more than that variance;
2. higher end recall than the current count;
3. the time it adds per scan, reported against the scan duration of the cost model.

Then `TRIAGE_PREFILTER=bm25` or `hybrid`, whichever is the simpler one that meets the rule, becomes
the default for scans whose candidates exceed the cap. A lower cap (fewer tokens for the select role)
is tried only after that, with the same rule.

## Risks / Trade-offs

- **Gold from the writer's facts is narrow.** Another passage may also support the answer; recall on
  gold is a lower bound of usefulness, and a "miss" may be a good alternative. The report says so and
  shows the triage outcome next to recall.
- **Synthetic distractors are not a customer folder.** The haystack tests the cut, not the variety of a
  real intranet.
- **Bias of the queries.** Search terms are our own; BM25 rewards them. Embeddings help where the
  document says it differently. The breakdown shows which.
- **One more service** if embeddings are needed: an embedding model, with its own licence check.
- **The round-robin merge may be the real loss.** If gold passages are dropped by the merge rather than
  by the cut, the fix is in step 2 (a second round, or picks weighted by part), not a pre-filter; the
  rank-in-part breakdown shows which.

## Open questions

- Whether the unfiltered reference at 1,000 documents is worth its tokens (synthetic route, operator
  login). Default: run it at 250 and at 1,000 documents, five runs each, within an evaluation token
  budget the owner sets.
