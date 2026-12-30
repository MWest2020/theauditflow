-- Ingest first, then the model step (openspec/changes/add-ingest-first), and the model's spend.
--
-- `scan.mode`: `full` runs from reading to the model; `ingest` stops before any model call and ends in
-- state `ingested`. The model step on an ingested scan sets `model_requested_*` and queues a `model` job.
-- `scan.masking_choice`: the choice made when the model was started; effective masking is the workspace
-- setting OR this choice (ADR 0014, addendum). `scan.estimate_tokens`: the model step's estimate.
-- `llm_call.cost_usd` and `scan.cost_usd`: what billed calls cost at list price (models/prices.yaml).
-- `model_spend`: the month's billed total per provider, amounts only (no tenant content), so the monthly
-- cap is checked across workspaces without reading tenant rows.

alter table scan drop constraint scan_state_check;
alter table scan add constraint scan_state_check
  check (state in ('queued', 'running', 'ingested', 'succeeded', 'partial', 'failed'));
alter table scan add column mode text not null default 'full' check (mode in ('full', 'ingest'));
alter table scan add column model_requested_by text;
alter table scan add column model_requested_at timestamptz;
alter table scan add column masking_choice text check (masking_choice in ('on', 'off'));
alter table scan add column estimate_tokens bigint;
alter table scan add column cost_usd numeric(12, 6) not null default 0;

alter table llm_call add column cost_usd numeric(12, 6) not null default 0;

alter table job drop constraint job_kind_check;
alter table job add constraint job_kind_check check (kind in ('source', 'analyse', 'model'));

create table model_spend (
  month date not null,
  provider text not null,
  usd numeric(14, 6) not null default 0,
  calls bigint not null default 0,
  input_tokens bigint not null default 0,
  output_tokens bigint not null default 0,
  updated_at timestamptz not null default now(),
  primary key (month, provider)
);
