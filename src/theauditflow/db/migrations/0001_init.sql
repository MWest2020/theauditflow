-- Initial schema (add-demo design: data model). Every tenant table carries workspace_id NOT NULL;
-- the global tables are listed in theauditflow.db.GLOBAL_TABLES. No column holds file bytes.

create table workspace (
  id uuid primary key,
  name text not null,
  created_at timestamptz not null default now()
);

create table audit (
  workspace_id uuid not null references workspace(id),
  id uuid not null,
  name text not null,
  -- {"<pack id>": ["<clause>", ...]}: the clauses in scope, per standard, in pack order.
  scope jsonb not null,
  created_at timestamptz not null default now(),
  primary key (workspace_id, id)
);

create table source (
  workspace_id uuid not null references workspace(id),
  id text not null,
  kind text not null check (kind in ('nextcloud', 'drive', 'folder')),
  label text not null,
  position int not null,
  primary key (workspace_id, id)
);

create table scan (
  workspace_id uuid not null references workspace(id),
  id uuid not null,
  audit_id uuid not null,
  state text not null check (state in ('queued', 'running', 'succeeded', 'partial', 'failed')),
  reason text,
  step text not null default 'queued',
  provider text not null,
  data_class text not null,
  started_by text not null,
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  -- {"<step>": {"done": n, "total": m}}
  progress jsonb not null default '{}',
  prompt_versions jsonb not null default '{}',
  token_budget bigint not null,
  primary key (workspace_id, id),
  foreign key (workspace_id, audit_id) references audit(workspace_id, id)
);
-- One active scan per workspace.
create unique index scan_one_active on scan (workspace_id) where state in ('queued', 'running');

create table scan_source (
  workspace_id uuid not null,
  scan_id uuid not null,
  source_id text not null,
  state text not null check (state in ('queued', 'running', 'done', 'failed')),
  check_ok boolean,
  can_write boolean,
  stop_code text,
  warnings jsonb not null default '[]',
  primary key (workspace_id, scan_id, source_id),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id),
  foreign key (workspace_id, source_id) references source(workspace_id, id)
);

create table document (
  workspace_id uuid not null,
  id text not null,
  source_id text not null,
  native_id text not null,
  path text not null,
  name text not null,
  media_type text not null,
  size bigint,
  modified timestamptz,
  author text,
  revision text,
  primary key (workspace_id, id),
  unique (workspace_id, source_id, native_id),
  foreign key (workspace_id, source_id) references source(workspace_id, id)
);

-- One row per distinct content of a document: same bytes and extractor version, same row.
create table document_version (
  workspace_id uuid not null,
  id uuid not null,
  document_id text not null,
  bytes_sha256 text not null,
  text_sha256 text,
  extractor_version text not null,
  status text not null check (status in ('read', 'unreadable', 'skipped')),
  skip_reason text,
  detail text,
  -- The document's own properties (author, modified) from DOCX/XLSX core properties or the PDF info.
  properties jsonb not null default '{}',
  created_at timestamptz not null default now(),
  primary key (workspace_id, id),
  unique (workspace_id, document_id, bytes_sha256, extractor_version),
  foreign key (workspace_id, document_id) references document(workspace_id, id)
);

create table passage (
  workspace_id uuid not null,
  version_id uuid not null,
  ordinal int not null,
  anchor jsonb not null,
  label text not null,
  text text not null,
  -- The passage speaks to an AI or assessor directly (a planted instruction): never evidence.
  addresses_model boolean not null default false,
  primary key (workspace_id, version_id, ordinal),
  foreign key (workspace_id, version_id) references document_version(workspace_id, id)
);

-- What one scan saw of each document, and how far it got.
create table scan_document (
  workspace_id uuid not null,
  scan_id uuid not null,
  document_id text not null,
  version_id uuid,
  status text not null check (status in ('queued', 'reading', 'read', 'unreadable', 'skipped', 'failed')),
  skip_reason text,
  detail text,
  duplicate_group text,
  is_primary boolean not null default true,
  primary key (workspace_id, scan_id, document_id),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id),
  foreign key (workspace_id, document_id) references document(workspace_id, id)
);

create table duplicate_group (
  workspace_id uuid not null,
  scan_id uuid not null,
  id text not null,
  kind text not null check (kind in ('exact', 'version')),
  primary_document_id text not null,
  document_ids jsonb not null,
  differences jsonb not null,
  primary key (workspace_id, scan_id, id),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id)
);

create table claim (
  workspace_id uuid not null,
  scan_id uuid not null,
  id text not null,
  document_id text not null,
  version_id uuid not null,
  ordinal int not null,
  topic text not null,
  statement text not null,
  quote_start int not null,
  quote_end int not null,
  primary key (workspace_id, scan_id, id),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id),
  foreign key (workspace_id, version_id, ordinal) references passage(workspace_id, version_id, ordinal)
);

create table topic_statement (
  workspace_id uuid not null,
  scan_id uuid not null,
  topic text not null,
  ordinal int not null,
  text text not null,
  claim_ids jsonb not null,
  primary key (workspace_id, scan_id, topic, ordinal),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id)
);

create table contradiction (
  workspace_id uuid not null,
  scan_id uuid not null,
  id text not null,
  topic text not null,
  claim_a text not null,
  claim_b text not null,
  explanation text not null,
  requirement_keys jsonb not null,
  primary key (workspace_id, scan_id, id),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id)
);

-- Requirement assessment: one proposal per requirement per scan. Old scans keep theirs.
create table proposal (
  workspace_id uuid not null,
  scan_id uuid not null,
  requirement_key text not null,
  state text not null check (state in ('conform', 'minor', 'major', 'unclear_interview', 'not_assessed')),
  reason_code text,
  basis text not null check (basis in ('quote', 'absence')),
  rationale text not null,
  -- The model's own wording when its proposal was not accepted; kept for the record, never shown as a finding.
  model_answer jsonb,
  -- [{"document_id", "version_id", "ordinal", "start", "end"}]: verified slices only.
  quotes jsonb not null,
  candidates int not null,
  sent int not null,
  dropped_quotes int not null default 0,
  primary key (workspace_id, scan_id, requirement_key),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id)
);

create table action_proposal (
  workspace_id uuid not null,
  scan_id uuid not null,
  requirement_key text not null,
  text text not null,
  -- [{"role", "text"}]
  questions jsonb not null,
  primary key (workspace_id, scan_id, requirement_key),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id)
);

-- Auditor decisions, notes and action changes (ADR 0006): insert only.
create table decision (
  workspace_id uuid not null references workspace(id),
  id bigint generated always as identity,
  target_type text not null check (target_type in ('requirement', 'contradiction', 'action')),
  target_key text not null,
  field text not null,
  value text,
  note text not null,
  actor text not null,
  at timestamptz not null default now(),
  primary key (workspace_id, id)
);

-- Audit trail: who did what, with fixed codes and ids only. Insert only.
create table event (
  workspace_id uuid not null references workspace(id),
  id bigint generated always as identity,
  at timestamptz not null default now(),
  actor text not null,
  action text not null,
  object_type text not null,
  object_id text not null,
  outcome text not null,
  primary key (workspace_id, id)
);

create function refuse_change() returns trigger language plpgsql as $$
begin
  raise exception '% is append-only', tg_table_name;
end $$;

create trigger decision_append_only before update or delete on decision
  for each row execute function refuse_change();
create trigger event_append_only before update or delete on event
  for each row execute function refuse_change();

-- Job queue: ids and counters only (claimed with FOR UPDATE SKIP LOCKED).
create table job (
  id uuid primary key,
  workspace_id uuid not null references workspace(id),
  scan_id uuid not null,
  kind text not null check (kind in ('source', 'analyse')),
  source_id text not null default '',
  state text not null check (state in ('queued', 'running', 'done', 'failed')),
  attempts int not null default 0,
  max_attempts int not null default 3,
  run_after timestamptz not null default now(),
  lease_until timestamptz,
  error text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (scan_id, kind, source_id)
);
create index job_ready on job (run_after) where state = 'queued';

create table llm_call (
  workspace_id uuid not null,
  id bigint generated always as identity,
  scan_id uuid not null,
  role text not null,
  provider text not null,
  model_id text not null,
  prompt_version text not null,
  input_tokens int not null,
  output_tokens int not null,
  stop_reason text not null,
  outcome text not null,
  cached boolean not null,
  at timestamptz not null default now(),
  primary key (workspace_id, id),
  foreign key (workspace_id, scan_id) references scan(workspace_id, id)
);

-- Accepted model answers by request hash: a retried or repeated scan does not pay twice.
create table llm_result (
  workspace_id uuid not null references workspace(id),
  request_sha256 text not null,
  role text not null,
  prompt_version text not null,
  provider text not null,
  model_id text not null,
  parsed jsonb not null,
  input_tokens int not null,
  output_tokens int not null,
  created_at timestamptz not null default now(),
  primary key (workspace_id, request_sha256)
);
