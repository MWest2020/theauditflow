---
status: current
last_reviewed: 2026-12-24
---

# Data model

PostgreSQL only ([ADR 0002](../explanation/adr/0002-python-fastapi-postgresql.md)). Migrations are SQL
files in `src/theauditflow/db/migrations/`, applied in order by `theauditflow migrate` (the init
container in a cluster), one transaction each, under an advisory lock.

## Row-level security

Every tenant table carries `workspace_id NOT NULL`, has row-level security enabled and forced, and
one policy `workspace_isolation`: `workspace_id = current_workspace()`, for reading and for writing
(migration `0002_platform.sql`). `Database.tx(workspace_id)` opens a transaction and sets
`app.workspace_id`; without it the setting is NULL, every tenant table reads empty and no insert
passes. Queries still name `workspace_id = %(ws)s` themselves: two locks, not one. `FORCE` applies
the policy to the table owner too; the application's database role must not be a superuser and must
not have `BYPASSRLS` (tests run as such a role and check it). `membership` also shows a user their
own rows (`app.user_id`), so their workspaces can be listed.

Global tables hold no tenant content: `workspace` (id, name, account, creator, plan and the operator's own token budget for it, migration `0004_workspace_plan.sql`), `account`,
`app_user` (issuer, subject, e-mail, display name), `job` (ids and counters; the worker claims
across workspaces) and `schema_migration`. A catalog test fails on any table that is neither in
that list (`theauditflow.db.GLOBAL_TABLES`) nor carries `workspace_id`, forced RLS and the policy.

Not done yet: a separate owner role for migrations (the application role owns the tables and could
in principle switch RLS off); see the gaps in the platform-foundation change.

| Table | Holds |
|---|---|
| `account`, `app_user` | One account per user (made at first sign-in; billing attaches here later); the user by OIDC issuer and subject, or by e-mail until their first sign-in |
| `workspace`, `membership` | Workspaces, and per workspace each member's role: `owner`, `consultant`, `auditor` or `viewer` |
| `audit` | Per workspace its audit, with the clauses in scope per standard, and the planned audit: date, auditor, firm, scope note, who changed it and when |
| `workspace_style` | Per workspace the organisation's display name, primary colour (light; dark given or derived, both checked for contrast), logo (PNG, JPEG or sanitised SVG, at most 200 KB, the only binary column), who changed it and when |
| `source` | Configured sources in configuration order (id, kind, label) |
| `scan`, `scan_source`, `scan_document` | One row per scan (state, step, progress per step, reason, token budget, prompt versions); per source the check result; per document what this scan saw: status, skip reason, error, duplicate group, primary |
| `document` | Source, native id, path, name, media type, size, modified, author, revision |
| `document_version` | One row per distinct content: bytes and text SHA-256, extractor version, status, the document's own properties. Same bytes and extractor: reused, not read again |
| `passage` | Text per version with its anchor (page, heading path, sheet and rows, lines) and a flag for text that speaks to an AI |
| `duplicate_group` | Exact and version groups per scan, primary, differences by anchor |
| `claim`, `topic_statement`, `contradiction` | What each primary document says per topic (quote as offsets into a passage), the landscape statements with their claim ids, contradictions with both claims and linked requirements |
| `proposal`, `action_proposal` | Requirement assessment per scan (state, reason code, basis, rationale, verified quotes as offsets, candidate and sent passage counts, dropped quotes, the model's answer when refused); proposed action text and interview questions |
| `decision` | Decisions, notes and action changes, auditor confirmations (`field = confirmation`) and primary-document choices (`target_type = document`), each with the user and `basis` (what it was made on). Insert-only: a trigger refuses UPDATE and DELETE |
| `event` | Audit log: actor and actor id, action, object, outcome (`ok`, `denied`, or `refused` for a style or logo the API would not accept), request id; never content. Insert-only by trigger; only the retention job deletes, and never an event younger than 365 days |
| `job` | Queue: one `source` job per source and one `analyse` job per scan; ids and counters only |
| `llm_call`, `llm_result` | Every model call (role, provider, model id, prompt version, tokens, outcome, cached); accepted answers by request hash |

No column holds file bytes (no `bytea` at all); a test scans every table after a scan of the
synthetic set for PDF, ZIP and PNG signatures. A new scan adds rows; older scans' proposals and all
decisions stay.

## Job queue

`job` rows are claimed with `FOR UPDATE SKIP LOCKED`, with a 60-second lease renewed every 15
seconds and three attempts with exponential delay. When the last source job of a scan ends, the
analysis job is enqueued (once: a unique key per scan and kind). At start the worker closes scans
(in every workspace) that are open without a job that can run them (`failed: interrupted`); a job whose lease ran out is
claimed again and resumes from stored versions and cached answers. One active scan per workspace is
enforced by a partial unique index.
