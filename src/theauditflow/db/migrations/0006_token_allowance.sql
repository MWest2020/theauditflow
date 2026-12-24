-- Token allowances (src/theauditflow/allowance.py): offers are capped on tokens, not on scans. A grant
-- gives tokens until it expires: the one-off scan's allowance, each month's allowance of a subscription
-- (kept for two more months), a top-up, or tokens given back after a scan that failed on our side.
-- Usage is what llm_call records; it is taken from the grant that expires first. A workspace without any
-- grant is not metered by allowance (trial, own key, open source): only the per-scan budget applies.

alter table workspace add column monthly_tokens bigint check (monthly_tokens is null or monthly_tokens > 0);
alter table scan add column allowance_limited boolean not null default false;

create table token_grant (
  workspace_id uuid not null references workspace(id),
  id bigint generated always as identity,
  kind text not null check (kind in ('scan', 'monthly', 'topup', 'refund', 'adjust')),
  tokens bigint not null check (tokens > 0),
  granted_at timestamptz not null default now(),
  valid_until timestamptz not null,
  note text not null default '',
  granted_by text not null default 'operator',
  primary key (workspace_id, id),
  check (valid_until > granted_at)
);
create index token_grant_valid on token_grant (workspace_id, valid_until);
create index llm_call_at on llm_call (workspace_id, at);

alter table token_grant enable row level security;
alter table token_grant force row level security;
create policy workspace_isolation on token_grant
  using (workspace_id = current_workspace()) with check (workspace_id = current_workspace());
