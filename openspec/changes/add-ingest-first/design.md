# Design: ingest first, the model step, and the monthly spend

## Context

A scan is one `source` job per source (no model) and one `analyse` job (dedup, masking, then the model
roles). Every model call goes through `DbCaller`, which records tokens in `llm_call`. The provider is
chosen per process (`LLM_PROVIDER`); `fake` replays hand-written answers, every other provider calls a
model outside the instance.

## Decisions

- **One scan, two phases.** An ingest-only scan is a normal scan with `mode = 'ingest'`; its `analyse`
  job stops after dedup, the masking preview and the estimate, and closes the scan as `ingested`. The
  model step sets `model_requested_at`, queues the scan again and adds a `model` job, which runs the
  same `run_analyse` from the stored passages. One record holds both phases, so the scan panel, the
  overview and the export need no second kind of scan. `ingested` is not an active state: another scan
  may start, and the overview keeps showing the last analysed scan.
- **Only the latest scan** can get its model step: an older ingested scan would analyse a picture that
  a newer scan replaced.
- **Masking choice per scan** (`scan.masking_choice`). Effective masking is the workspace setting OR the
  scan's choice. An `off` choice on a workspace whose owner switched masking on is refused (409
  `masking_required`), so the owner's setting stays the floor (ADR 0014). An `on` choice on an instance
  that cannot mask is refused (409 `masking_unavailable`). The API stays neutral when no choice is
  sent (the workspace setting applies); the screen proposes `on` for a cloud provider when the
  instance can mask.
- **Preview without sending.** The ingest phase runs `mask_inputs` with our own recogniser and stores the
  usual masking report with `preview: true`. Its detections are cached per text, so the model step does
  not run the recogniser again. A recogniser that is down does not fail the ingest; the preview says so.
- **Prices in a file**, `models/prices.yaml` (USD per million tokens, tiers by prompt length), read from
  the folder of `LLM_MODELS_FILE`. A model id without a price is priced at the most expensive entry, so
  the ledger errs high. Only billed providers (`anthropic`, later `bedrock`) cost money; `claude_cli` runs
  under a subscription and `fake` calls nothing.
- **Ledger.** `llm_call.cost_usd` per call, `scan.cost_usd` per scan (tenant tables), and the global table
  `model_spend` (month, provider, USD, calls, tokens): amounts only, so the cap can be checked across
  workspaces without reading tenant rows. It is written in the same transaction as the call record.
- **Soft cap.** Refused up front when the month's billed spend is at or above the cap; during a scan the
  caller adds its own spend to the month's figure read at its start and stops the scan (partial,
  `monthly_budget`) when the cap is reached. Two workers could together overshoot by at most one call
  each; the cap sits below the credit for that reason.
- **Found in review, built in.** The model step clears the ingest's masking preview and its `mask`
  progress, so an unmasked step never keeps a "nothing was sent" report; a model step whose estimate is
  over the budget is refused up front (`over_budget`), so the scan stays `ingested`; an ingest job claimed
  again after its scan got its model step does nothing (the `model` job runs the step); refusals and scan
  reasons for the monthly cap carry no amounts, because the month's total spans workspaces.
