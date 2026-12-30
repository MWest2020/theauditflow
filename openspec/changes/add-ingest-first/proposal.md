# Add ingest first: read without a model, then choose the model step

## Why

The owner (29 December 2026): "Inlezen zonder model is wat we willen. In elk geval de optie." His flow is
ingestion without a model, then the model step; if the model is in the cloud, a choice to mask (encode
and decode) or not; then everything as normal.

Ingestion is code already: list, fetch, hash, extract, passages, duplicates and versions, unreadable
files. No model is called before the claims step. But a scan runs straight through from reading to the
model, so a user cannot look at what was read, what was found unreadable, what masking would replace and
what the model step will cost before anything leaves the instance. The masking choice is only the
owner's workspace setting, not a choice at the moment text would go to a cloud model.

The dev cluster may now call the Anthropic API for demo scans, paid from a monthly credit. That credit
should be used, and not exceeded: today nothing records what a scan cost in money or stops cloud scans
near a monthly cap.

## What Changes

- **Scan mode `ingest`** ("ingest only"): source jobs, duplicates and versions, a masking preview
  (counts only, with our own recogniser, when the instance can mask) and the token estimate of the model
  step; no model call. The scan ends in a new state `ingested`.
- **The model step** on an ingested scan, started explicitly (`POST .../scans/{id}/model`), reuses what
  was read. With a cloud provider the request carries the masking choice; the screen proposes masking on
  when the instance can mask. A workspace whose owner switched masking on cannot be scanned unmasked; a
  choice to mask applies to that scan only. A full scan (`mode: full`, the default) works as before and
  takes the same choice.
- **Cost per call and per scan**: the price list for each model id in `models/prices.yaml`; every billed
  call records its cost, every scan its total.
- **A monthly ledger and a soft cap**: a global table with the month's spend per provider (no tenant
  content); a cloud scan or model step is refused at or above `LLM_MONTHLY_BUDGET_USD`; a running scan
  stops cleanly (partial) when the cap is reached.
- **A report line** for the operator: `theauditflow spend` prints the month's use against the monthly
  credit.

## Out of scope

- Choosing a different provider per scan. The provider is one per deployment (configuration); a local
  model provider does not exist yet (add-demo 6.2 and the owner's issue on Bedrock).
- OCR or layout models at ingestion. Ingestion stays code; scanned PDFs stay "unreadable: no text layer".
- Showing an instance's spend to workspace users: it spans tenants. Each scan shows its own cost.
- Changing the owner's masking setting or its default (ADR 0014, open question on new workspaces).

## Impact

- Code: `worker/scan.py`, `worker/main.py`, `worker/queue.py`, `store.py`, `api/app.py`, `api/schemas.py`,
  `spend.py` (new), `config.py`, `cli.py`, migration `0012_ingest_and_spend.sql`, the scan panel in `web/`.
- Docs: `llm-provider.md`, `configuration.md`, `api.md`, ADR 0014 (an addendum on the per-scan choice), a
  reference page on what a model would add at ingestion, the roadmap.
