# Tasks: add-passage-recall

Group 1 and 2 are measurement only and change no product behaviour; group 3 starts only after the
report of group 2 and the owner's go.

## 1. Gold and records

- [x] 1.1 Gold passage builder for the three lab companies (facts and writer quotes) and gold documents for the framework sets; error on a quote found nowhere
- [x] 1.2 Passage keys after `candidates` and after selection in the scan record, without text
- [x] 1.3 Recall per step with the breakdowns (kind, length third, position, parts, rank in part), split quotes apart, part failures and part sizes, from stored runs
- [x] 1.4 verify.sh: builder and recall tests on the demo set with the fake provider

## 2. Measurement

- [x] 2.1 Recall on the existing runs of the lab companies and framework sets (no cut applies; step 2 only)
- [x] 2.2 Haystack builder, 250 and 1,000 documents, off-topic and same-subject, seeded; step 1 recall without a model call
- [ ] 2.3 Five runs per haystack with the current count; the unfiltered reference (second selection round) only where step 1 loses gold
- [ ] 2.4 Report `docs/reference/eval-<date>-passage-recall.md`, with the length-third and rank-in-part breakdowns and tokens per run; says whether the loss is in the cut or in the merge
- [x] 2.5 verify.sh: the haystack builder is deterministic for a seed

## 3. Pre-filter (only if 2.4 shows the cut loses passages; a loss in the merge is fixed in step 2 instead)

- [x] 3.1 Context line by code (document name, heading path); BM25 with length normalisation; measured alone first
- [ ] 3.2 Only if BM25 alone falls short: local embedding service, own instance, licence check, no egress; vectors in memory only; errors never zero vectors; reciprocal rank fusion
- [x] 3.3 `TRIAGE_PREFILTER` setting (`count` default, `bm25`; `hybrid` waits on 3.2); recorded per scan
- [ ] 3.4 Five runs per haystack size; default changed only if the rule of the spec holds; configuration and cost model updated
- [ ] 3.5 verify.sh: pre-filter unit tests, the below-cap path runs no pre-filter, the failed-embedding path
