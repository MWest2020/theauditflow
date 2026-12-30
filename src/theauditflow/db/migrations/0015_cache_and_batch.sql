-- What the prompt cache and the Message Batches API did for a call's price (openspec/changes/add-model-savings).
--
-- `llm_call.input_tokens` stays the whole prompt; `cache_read_tokens` and `cache_write_tokens` are the parts
-- of it read from and written to the provider's prompt cache. `llm_call.batch`: made in a batch.
-- `job.batch`: a job of an evaluation run that asks the model in batches. Only the evaluation's own process
-- claims it, so the deployment's worker never waits hours for a batch.

alter table llm_call add column cache_read_tokens int not null default 0;
alter table llm_call add column cache_write_tokens int not null default 0;
alter table llm_call add column batch boolean not null default false;
alter table job add column batch boolean not null default false;
