-- A customer's own standard (src/theauditflow/own_standards.py): the customer uploads the norm document
-- they hold a licence for, the requirement structure (number, title, text) is extracted into a draft,
-- the customer reviews and edits it, then activates it as a pack of this workspace only. The uploaded
-- file itself is not kept (ADR 0004): only the extracted list and a hash of the upload.
--
-- Both tables are tenant tables: forced row-level security, deleted with the workspace
-- (`theauditflow delete-workspace`). No other workspace, and no shared pack, ever reads them.

create table own_standard (
  workspace_id uuid not null references workspace(id),
  id text not null check (id ~ '^own-[a-z0-9][a-z0-9-]{1,43}$'),
  name text not null check (length(name) between 3 and 120),
  short_name text not null check (length(short_name) between 3 and 20),
  status text not null default 'draft' check (status in ('draft', 'active')),
  revision integer not null default 1 check (revision > 0),
  source_name text not null default '',
  source_sha256 text not null default '',
  -- The customer's statement that their licence lets them use this text here, including processing by
  -- the model provider; who confirmed it and when. Activation needs it.
  licence_confirmed_by text,
  licence_confirmed_at timestamptz,
  created_by text not null,
  created_at timestamptz not null default now(),
  updated_by text not null,
  updated_at timestamptz not null default now(),
  primary key (workspace_id, id)
);

create table own_requirement (
  workspace_id uuid not null,
  standard_id text not null,
  position integer not null check (position >= 0),
  clause text not null check (length(clause) between 1 and 24),
  theme text not null check (length(theme) between 3 and 60),
  label text not null check (length(label) between 3 and 80),
  text text not null check (length(text) between 10 and 4000),
  documented_information_required boolean not null default false,
  included boolean not null default true,
  primary key (workspace_id, standard_id, clause),
  foreign key (workspace_id, standard_id) references own_standard (workspace_id, id) on delete cascade
);

do $$
declare t text;
begin
  foreach t in array array['own_standard', 'own_requirement'] loop
    execute format('alter table %I enable row level security', t);
    execute format('alter table %I force row level security', t);
    execute format(
      'create policy workspace_isolation on %I using (workspace_id = current_workspace()) '
      'with check (workspace_id = current_workspace())', t);
  end loop;
end $$;
