-- What the select role decided last time, per requirement: for every candidate passage (by a hash of
-- its document and text) whether it was kept. A rescan asks the model only about passages it has not
-- seen; unchanged passages keep their decision, so an unchanged requirement sends triage the same
-- passages and is answered from the cache (src/theauditflow/analysis/pipeline.py, select_with_memory).

create table selection_memory (
  workspace_id uuid not null references workspace(id),
  key text not null,
  seen jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (workspace_id, key)
);

alter table selection_memory enable row level security;
alter table selection_memory force row level security;
create policy workspace_isolation on selection_memory
  using (workspace_id = current_workspace()) with check (workspace_id = current_workspace());
