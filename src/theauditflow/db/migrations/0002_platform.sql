-- Platform foundation (add-platform-foundation design): accounts, users, memberships with four roles,
-- forced row-level security on every tenant table, decisions and events that name a user, and the
-- retention rule for the event log. Global tables are listed in theauditflow.db.GLOBAL_TABLES; a
-- test fails on any table that is neither global nor protected by the policy below.

-- Owner of workspaces; quotas and billing attach here later. One per user, made at first sign-in.
create table account (
  id uuid primary key,
  name text not null,
  created_at timestamptz not null default now()
);

-- A person. Issuer and subject come from the OIDC token; a user added by e-mail before their first
-- sign-in has neither until then (linked on a verified e-mail address).
create table app_user (
  id uuid primary key,
  email text not null,
  issuer text,
  subject text,
  display_name text not null default '',
  account_id uuid references account(id),
  created_at timestamptz not null default now(),
  last_seen_at timestamptz,
  unique (issuer, subject)
);
create unique index app_user_email on app_user (lower(email));

alter table workspace add column account_id uuid references account(id);
alter table workspace add column created_by uuid references app_user(id);

create table membership (
  workspace_id uuid not null references workspace(id),
  user_id uuid not null references app_user(id),
  role text not null check (role in ('owner', 'consultant', 'auditor', 'viewer')),
  added_by uuid references app_user(id),
  added_at timestamptz not null default now(),
  primary key (workspace_id, user_id)
);
create index membership_user on membership (user_id);

-- Decisions name the user; `basis` holds what the decision was made on (the proposal's fingerprint,
-- or the confirmed state), so a later scan can flag "evidence changed since decision".
-- Confirmations by an auditor and primary-document choices are rows in the same append-only table.
alter table decision add column actor_id uuid references app_user(id);
alter table decision add column basis text;
alter table decision drop constraint decision_target_type_check;
alter table decision add constraint decision_target_type_check
  check (target_type in ('requirement', 'contradiction', 'action', 'document'));

alter table event add column actor_id uuid;
alter table event add column request_id text;
create index event_recent on event (workspace_id, at desc, id desc);

-- Events: append-only, except that the retention job may delete events older than 365 days. The
-- floor is here, in the database: no setting and no code path can remove a younger event.
create function event_guard() returns trigger language plpgsql as $$
begin
  if tg_op = 'DELETE' and current_setting('app.event_retention', true) = 'on'
     and old.at < now() - interval '365 days' then
    return old;
  end if;
  raise exception 'event is append-only';
end $$;
drop trigger event_append_only on event;
create trigger event_append_only before update or delete on event
  for each row execute function event_guard();

-- Row-level security. The helper (theauditflow.db.Database.tx) sets app.workspace_id per transaction;
-- without it the setting is NULL and every policy is false: zero rows, and no insert passes.
-- FORCE applies the policy to the table owner as well; the application role is never a superuser.
create function current_workspace() returns uuid language sql stable as $$
  select nullif(current_setting('app.workspace_id', true), '')::uuid
$$;
create function current_app_user() returns uuid language sql stable as $$
  select nullif(current_setting('app.user_id', true), '')::uuid
$$;

do $$
declare t text;
begin
  foreach t in array array[
    'audit', 'source', 'scan', 'scan_source', 'document', 'document_version', 'passage', 'scan_document',
    'duplicate_group', 'claim', 'topic_statement', 'contradiction', 'proposal', 'action_proposal',
    'decision', 'event', 'llm_call', 'llm_result'
  ] loop
    execute format('alter table %I enable row level security', t);
    execute format('alter table %I force row level security', t);
    execute format(
      'create policy workspace_isolation on %I using (workspace_id = current_workspace()) '
      'with check (workspace_id = current_workspace())', t);
  end loop;
end $$;

-- Memberships: the current workspace's rows, and the signed-in user's own rows (to list their
-- workspaces). Writes only inside the current workspace.
alter table membership enable row level security;
alter table membership force row level security;
create policy workspace_isolation on membership
  using (workspace_id = current_workspace() or user_id = current_app_user())
  with check (workspace_id = current_workspace());
