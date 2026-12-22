-- The planned audit per workspace (where does the audit stand) and the organisation's style (display
-- name, logo, primary colour per theme). Both are tenant rows under the same row-level security.

alter table audit add column planned_on date;
alter table audit add column auditor_name text not null default '';
alter table audit add column auditor_org text not null default '';
alter table audit add column plan_scope text not null default '';
alter table audit add column plan_updated_at timestamptz;
alter table audit add column plan_updated_by text;

-- One row per workspace, written only by an owner (permission `manage`). Colours are checked for
-- contrast by the API before they are stored; the logo is a sanitised SVG or a PNG/JPEG, size-capped
-- here as well.
create table workspace_style (
  workspace_id uuid primary key references workspace(id),
  display_name text not null default '' check (char_length(display_name) <= 80),
  accent text check (accent ~ '^#[0-9a-f]{6}$'),
  accent_dark text check (accent_dark ~ '^#[0-9a-f]{6}$'),
  accent_dark_derived boolean not null default true,
  logo bytea check (logo is null or octet_length(logo) <= 204800),
  logo_type text check (logo_type in ('image/png', 'image/jpeg', 'image/svg+xml')),
  logo_sha256 text,
  updated_at timestamptz not null default now(),
  updated_by text not null default '',
  check ((logo is null) = (logo_type is null))
);

alter table workspace_style enable row level security;
alter table workspace_style force row level security;
create policy workspace_isolation on workspace_style
  using (workspace_id = current_workspace()) with check (workspace_id = current_workspace());
