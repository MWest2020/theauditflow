-- The plan of a workspace and, optionally, its own token budget per scan (src/theauditflow/plans.py).
-- Set by the operator only; the API never writes these columns.

alter table workspace add column plan text not null default 'trial'
  check (plan in ('trial', 'open_source', 'own_key', 'consultancy', 'scan_included', 'saas_included', 'enterprise'));
alter table workspace add column token_budget bigint check (token_budget is null or token_budget > 0);
