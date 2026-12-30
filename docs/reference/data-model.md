---
status: current
last_reviewed: 2026-12-30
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

Global tables hold no tenant content: `workspace` (id, name, account, creator, plan and the operator's own token budget for it, migration `0004_workspace_plan.sql`; the tokens a subscription gets each month, `0006_token_allowance.sql`; who may read the full text of its own standards, `norm_text_readers`, `0009_norm_text_access.sql`), `account`,
`app_user` (issuer, subject, e-mail, display name), `job` (ids and counters; the worker claims
across workspaces), `model_spend` (the month's billed model cost per provider: USD, calls, tokens;
amounts only, migration `0012_ingest_and_spend.sql`) and `schema_migration`. A catalog test fails on any table that is neither in
that list (`theauditflow.db.GLOBAL_TABLES`) nor carries `workspace_id`, forced RLS and the policy.

Not done yet: a separate owner role for migrations (the application role owns the tables and could
in principle switch RLS off); see the gaps in the platform-foundation change.

| Table | Holds |
|---|---|
| `account`, `app_user` | One account per user (made at first sign-in; billing attaches here later); the user by OIDC issuer and subject, or by e-mail until their first sign-in |
| `workspace`, `membership` | Workspaces, and per workspace each member's role: `owner`, `consultant`, `auditor` or `viewer` |
| `audit` | Per workspace its audit, with the clauses in scope per standard (any pack on disk; `scope_custom` when the operator set it, so seeding leaves it alone), and the planned audit: date, auditor, firm, scope note, who changed it and when |
| `workspace_style` | Per workspace the organisation's display name, primary colour (light; dark given or derived, both checked for contrast), logo (PNG, JPEG or sanitised SVG, at most 200 KB, the only binary column), who changed it and when |
| `source` | Configured sources in configuration order (id, kind, label) |
| `scan`, `scan_source`, `scan_document` | One row per scan (state, step, progress per step, reason, token budget, whether the budget was cut to what was left of the allowance, prompt versions); per source the check result; per document what this scan saw: status, skip reason, error, duplicate group, primary |
| `document` | Source, native id, path, name, media type, size, modified, author, revision |
| `document_version` | One row per distinct content: bytes and text SHA-256, extractor version, status, the document's own properties. Same bytes and extractor: reused, not read again |
| `passage` | Text per version with its anchor (page, heading path, sheet and rows, lines) and a flag for text that speaks to an AI |
| `duplicate_group` | Exact and version groups per scan, primary, differences by anchor |
| `claim`, `topic_statement`, `contradiction` | What each primary document says per topic (quote as offsets into a passage), the landscape statements with their claim ids, contradictions with both claims and linked requirements |
| `proposal`, `action_proposal` | Requirement assessment per scan (state, reason code, basis, rationale, verified quotes as offsets, candidate and sent passage counts, dropped quotes, the model's answer when refused); proposed action text and interview questions |
| `decision` | Decisions, notes and action changes, auditor confirmations (`field = confirmation`) and primary-document choices (`target_type = document`), each with the user and `basis` (what it was made on). Insert-only: a trigger refuses UPDATE and DELETE, except DELETE in the one transaction that deletes the whole workspace on request (`theauditflow delete-workspace`) |
| `event` | Audit log: actor and actor id, action, object, outcome (`ok`, `denied`, or `refused` for a style or logo the API would not accept), request id; never content. Insert-only by trigger; only the retention job deletes, and never an event younger than 365 days |
| `job` | Queue: one `source` job per source, one `analyse` job per scan, and a `model` job for the model step of an ingest-only scan; ids and counters only. `batch` marks the jobs of a batch evaluation, which only its own process claims (migration `0015_cache_and_batch.sql`) |

Since migration `0012_ingest_and_spend.sql` a `scan` also has its `mode` (`full`, or `ingest`: no model
call, ends in state `ingested`), who started its model step and when, the per-scan masking choice, the
model step's token estimate and its cost (`cost_usd`, the sum of its calls) ([ingest without a
model](ingest-without-model.md)).
Since migration `0013_scan_cache_salt.sql` a `scan` can carry its own `cache_salt`, which replaces the
instance's `LLM_CACHE_SALT` in that scan's request cache and selection memory keys. Only the evaluation
sets it (`eval-<salt>-<run>`), so each run asks the model again whichever worker runs its jobs; null for
every other scan.
Since migration `0014_scan_chapters.sql` a `scan` also has its `chapters`: the triage plan (pack, chapter
name, requirement keys), written when triage starts. The proposals of one chapter are stored together as
soon as the last one is there; a retried job deletes them and starts again.
| `llm_call`, `llm_result` | Every model call (role, provider, model id, prompt version, tokens, outcome, cached, cost at list price for billed providers; since migration `0015_cache_and_batch.sql` also the input tokens read from and written to the provider's prompt cache, and whether it ran in a batch); accepted answers by request hash |
| `masking_entry` | The workspace's masking dictionary (term, type, pattern or literal, case, whole word) and never-mask list ([ADR 0014](../explanation/adr/0014-personal-data-pseudonymised-before-model-calls.md)). Append-only: a removal sets `removed_at`/`removed_by`, so a scan's "what the model saw" is computed again with the entries it used. Migration `0011_masking.sql`; deleted with the workspace |
| `masking_detection` | The recogniser's spans per text hash and detector version: offsets and types, no text. A rescan asks the recogniser only for changed text; "what the model saw" needs no recogniser. Deleted with the workspace |
| `workspace.masking`, `scan.masking` | The owner's choice (`off` by default, `on`); a scan's masking report: counts per type, layer, dictionary entry id and document id, the versions and entry ids used, refused requests, unknown references, placeholders restored that came back without a bracket, quotes dropped for cutting a placeholder. Never a masked value. No table maps values to placeholders: the reverse map lives in worker memory for one scan |
| `proposal.trace` | Per requirement, the `passage_key` hashes after each step (candidates, each selection part with its picks, selected), for the recall measurement ([add-passage-recall](../../openspec/changes/add-passage-recall/proposal.md)). No text. Migration `0010_passage_trace.sql` |
| `own_standard`, `own_requirement` | A workspace's own standards ([own standards](own-standards.md)): name, short name, `draft` or `active`, revision, the upload's file name and SHA-256 (not the file), who confirmed the licence and when; per requirement its number, section, title, the customer's text (at most 4,000 characters), the documented-information flag and whether it is on. Migration `0008_own_standard.sql`; deleted with the workspace |
| `token_grant` | The token allowance: per grant its kind (`scan`, `monthly`, `topup`, `refund`, `adjust`), tokens, when given and until when, a note and who gave it. Usage is `llm_call` (not cached), taken from the grant that expires first (`src/theauditflow/allowance.py`) |

## Retention and deletion

Nothing a scan produces is deleted on a timer: text, quotes, proposals, decisions and model answers stay
for as long as the workspace exists, so a subscription keeps its history and a one-off scan keeps its
outcome for at least two years (the price page's promise; storage is cheap and the next audit needs it).
The event log has its own floor in the database (365 days, `EVENT_RETENTION_DAYS`, default 400).

On request, or at the end of a contract, the operator deletes a whole workspace:

```
uv run theauditflow delete-workspace <workspace id>                        # count only
uv run theauditflow delete-workspace <workspace id> --confirm <workspace id>
```

Every tenant table is emptied for that workspace in one transaction, children before parents; its jobs
go too, and the workspace row stays as "Deleted workspace" because the event log points at it. Events
hold no content and age out under their own floor. Not built yet: deletion from backups, an export
before deletion, and a member asking for it in the app (`tests/test_rescan_and_scope.py`).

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
