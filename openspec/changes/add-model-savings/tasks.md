# Tasks: add-model-savings

- [x] 1.1 Cache breakpoints on the system prompt, the topic list and the shared documents of selection
- [x] 1.2 Batch provider behind the port; `eval --batch/--no-batch`; batch jobs for the evaluation only
- [x] 1.3 Prices for cache reads, cache writes and batches; migration `0015_cache_and_batch.sql`; both caps in a batch
- [x] 1.4 Tests: prices, request shape, shared prefixes over a whole scan, batches, job ownership, the cap
- [ ] 1.5 One demo scan in the dev cluster: hit rate, cost and quality against the five runs of 30 December
- [ ] 1.6 First evaluation in batches: discount and hit rate as billed
