-- Masking before the model (ADR 0014, openspec/changes/add-pseudonymisation).
--
-- `workspace.masking`: the owner's choice, off by default, so no existing workspace changes unasked.
-- `masking_entry`: the workspace dictionary (always replaced) and the never-mask list (recogniser layer
-- only). Append-only: a removal marks the row, so a scan's "what the model saw" can be computed again with
-- the entries it used (their ids are in `scan.masking`). Deleted with the workspace.
-- `masking_detection`: the recogniser's spans per passage text hash and detector version (offsets and
-- types, no text), so a rescan runs the recogniser on changed text only and the view does not need it.
-- `scan.masking`: the scan's masking report: counts per type, layer, dictionary entry and document, the
-- versions and entry ids used; never a value.

alter table workspace add column masking text not null default 'off' check (masking in ('off', 'on'));

create table masking_entry (
  workspace_id uuid not null references workspace(id),
  id bigint generated always as identity,
  list text not null check (list in ('dictionary', 'never_mask')),
  term text not null check (length(term) between 1 and 200),
  kind text not null default '' check (kind = '' or kind ~ '^[A-Z][A-Z_]{1,23}$'),
  pattern boolean not null default false,
  case_sensitive boolean not null default false,
  whole_word boolean not null default true,
  created_by text not null,
  created_at timestamptz not null default now(),
  removed_by text,
  removed_at timestamptz,
  primary key (workspace_id, id)
);

create table masking_detection (
  workspace_id uuid not null references workspace(id),
  text_sha256 text not null,
  detector_version text not null,
  spans jsonb not null,
  created_at timestamptz not null default now(),
  primary key (workspace_id, text_sha256, detector_version)
);

alter table scan add column masking jsonb;

do $$
declare t text;
begin
  foreach t in array array['masking_entry', 'masking_detection'] loop
    execute format('alter table %I enable row level security', t);
    execute format('alter table %I force row level security', t);
    execute format(
      'create policy workspace_isolation on %I using (workspace_id = current_workspace()) '
      'with check (workspace_id = current_workspace())', t);
  end loop;
end $$;
