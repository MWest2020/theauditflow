# Tasks: add-ingest-first

## 1. Ingest only and the model step

- [x] 1.1 Migration: scan mode, state `ingested`, model step columns, masking choice, job kind `model`
- [x] 1.2 `run_analyse` stops after dedup, masking preview and estimate for an ingest scan; the `model` job runs the rest
- [x] 1.3 API: `POST /scans` takes mode and masking choice; `POST /scans/{id}/model`; refusals `masking_required`, `masking_unavailable`, `not_ingested`, `not_latest`
- [x] 1.4 Scan panel: "Ingest only", the masking choice for a cloud model, "Start the model step"
- [x] 1.5 verify.sh: ingest scan makes no model call and ends `ingested`; the model step gives the same results as a full scan; masking floor and choice tests

## 2. Spend

- [x] 2.1 `models/prices.yaml` and the cost of a call, with tiers and the unknown-model rule
- [x] 2.2 `llm_call.cost_usd`, `scan.cost_usd`, global `model_spend`
- [x] 2.3 Monthly cap at start and during a scan (`LLM_MONTHLY_BUDGET_USD`)
- [x] 2.4 `theauditflow spend` report line
- [x] 2.5 verify.sh: cost arithmetic, ledger rows, refusal at the cap, a stop during a scan

## 3. Docs and deployment

- [x] 3.1 Provider, configuration and API docs; ADR 0014 addendum; reference page on a model at ingestion
- [ ] 3.2 Dev cluster on `anthropic` (homelab manifests, key as an out-of-band Secret), one demo scan with its cost recorded
- [x] 3.3 verify.sh: the docs gate and the manifest check pass
