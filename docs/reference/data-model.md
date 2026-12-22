---
status: current
last_reviewed: 2026-12-22
---

# Data model

PostgreSQL only ([ADR 0002](../explanation/adr/0002-python-fastapi-postgresql.md)). Migrations are SQL
files in `src/theauditflow/db/migrations/`, applied in order by `theauditflow migrate` (the init
container in a cluster), one transaction each, under an advisory lock. Every table carries
`workspace_id NOT NULL` except the global ones (`workspace`, `schema_migration`); a test fails on a
table that lacks it. All tenant queries go through `Database.tx(workspace_id)`, which also sets
`app.workspace_id` for the row-level security of `add-platform-foundation`.

| Table | Holds |
|---|---|
| `workspace`, `audit` | The demo workspace and its audit, with the clauses in scope per standard |
| `source` | Configured sources in configuration order (id, kind, label) |
| `scan`, `scan_source`, `scan_document` | One row per scan (state, step, progress per step, reason, token budget, prompt versions); per source the check result; per document what this scan saw: status, skip reason, error, duplicate group, primary |
| `document` | Source, native id, path, name, media type, size, modified, author, revision |
| `document_version` | One row per distinct content: bytes and text SHA-256, extractor version, status, the document's own properties. Same bytes and extractor: reused, not read again |
| `passage` | Text per version with its anchor (page, heading path, sheet and rows, lines) and a flag for text that speaks to an AI |
| `duplicate_group` | Exact and version groups per scan, primary, differences by anchor |
| `claim`, `topic_statement`, `contradiction` | What each primary document says per topic (quote as offsets into a passage), the landscape statements with their claim ids, contradictions with both claims and linked requirements |
| `proposal`, `action_proposal` | Requirement assessment per scan (state, reason code, basis, rationale, verified quotes as offsets, candidate and sent passage counts, dropped quotes, the model's answer when refused); proposed action text and interview questions |
| `decision` | Auditor decisions, notes and action changes. Insert-only: a trigger refuses UPDATE and DELETE |
| `event` | Audit trail: actor, action, object, outcome (scan starts, decisions). Insert-only by trigger |
| `job` | Queue: one `source` job per source and one `analyse` job per scan; ids and counters only |
| `llm_call`, `llm_result` | Every model call (role, provider, model id, prompt version, tokens, outcome, cached); accepted answers by request hash |

No column holds file bytes (no `bytea` at all); a test scans every table after a scan of the
synthetic set for PDF, ZIP and PNG signatures. A new scan adds rows; older scans' proposals and all
decisions stay.

## Job queue

`job` rows are claimed with `FOR UPDATE SKIP LOCKED`, with a 60-second lease renewed every 15
seconds and three attempts with exponential delay. When the last source job of a scan ends, the
analysis job is enqueued (once: a unique key per scan and kind). At start the worker closes scans
that are open without a job that can run them (`failed: interrupted`); a job whose lease ran out is
claimed again and resumes from stored versions and cached answers. One active scan per workspace is
enforced by a partial unique index.
