# Add savings on model calls: prompt cache, batches, and their prices

## Why

A demo scan costs about USD 0.30 with some 130 calls, and every call pays the full input price for a prompt
that is largely the same as the one before it. A cost run on 250 documents and repeated evaluations are
planned, and evaluations are offline. The owner asked on 30 December 2026 to lower the cost, with the cost
ledger and the monthly cap still right.

## What Changes

- The `anthropic` provider marks the parts of a request that repeat within a scan, so the API reads them from
  its prompt cache.
- The selection step sends the documents before the requirement, so its calls share the documents.
- `theauditflow eval` asks the model through the Message Batches API (`--no-batch` for direct calls).
- The ledger records cache reads, cache writes and batch calls and prices them as the price list does.

## Out of scope

- Live scans in batches: a batch may take hours.
- Another model for a role: only on an evaluation (proposals in `docs/reference/model-choice.md`).

## Impact

- Code: `llm/`, `analysis/pipeline.py`, `worker/`, `spend.py`, `evaluation.py`, `models/prices.yaml`, migration
  `0015_cache_and_batch.sql`.
