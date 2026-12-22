---
status: draft
last_reviewed: 2026-12-22
---

# API

API-first: the screen calls only these endpoints, through a client generated from
`openapi/openapi.json` (committed; `verify.sh` fails when it drifts from the code). Errors are
`application/problem+json` with a stable `code`.

| Method and path | What it does |
|---|---|
| `GET /v1/overview` | One payload: standards in scope, dashboard (readiness, tiles, blockers), sources, documents, duplicate groups, landscape, contradictions, triage, preparation, capabilities, links |
| `POST /v1/audits/{audit_id}/requirements/{key}/decisions` | Record a decision on a requirement: `state` (`conform`, `minor`, `major`, `unclear_interview`, `not_applicable`, or `proposal` to return to the AI proposal, or null for a note alone) and `note`. `not_applicable` needs a note. Returns the requirement |
| `POST /v1/contradictions/{contradiction_id}/decisions` | `status` `open`, `confirmed` or `dismissed` (needs a note), or null for a note alone. Returns the contradiction |
| `POST /v1/audits/{audit_id}/actions/{action_id}/changes` | Change an action's `text` and/or `status` (`open`, `done`, `dropped`), with an optional note. Returns the action |
| `POST /v1/scans` | Start a scan of the configured sources (scan mode only). 202 with the scan id; 409 `scan_active` while one runs, 409 `scans_off` in sample mode |
| `GET /v1/scans/{scan_id}`, `GET /v1/scans/latest` | State, current step, done and total per step, per source, per document (status, skip reason, error), model calls, tokens and budget, model ids |
| `GET /v1/audits/{audit_id}/export.xlsx` | Seven-sheet workbook; every cell is text or a number, never a formula |
| `POST /v1/session`, `GET /v1/session`, `DELETE /v1/session` | Shared demo login (password mode only) |
| `GET /healthz`, `GET /readyz` | Liveness and readiness |

Requirement keys are `<pack id>:<clause>`, for example `iso27001-2022:A.5.18`; a clause number alone
is ambiguous because clauses 4 to 10 share their numbering across standards.

## Decisions are append-only

Every decision and action change is a new row with actor and time; nothing is changed or removed.
The newest row that sets a value is effective, and the full history comes back on the requirement,
contradiction or action (`decisions`, `changes`). With `DATABASE_URL` set they are rows in the
`decision` table, which a trigger keeps insert-only, and they survive restarts and new scans
(`capabilities.decisions_kept` is `database`). Without a database they live in process memory and
the screen says so. Every decision and every scan start also writes a row to the `event` table
(actor, action, object, outcome; insert-only).

## Scans

In `DATA_MODE=scan` the overview is the latest finished scan (`data_origin: scan`); before the first
scan every requirement is `not_assessed` with reason `not_scanned`. A scan is one job per source
plus one analysis job, run by the worker; see the [data model](data-model.md) and the
[model provider page](llm-provider.md).

## Writes from a browser

A write that carries an `Origin` header must come from the configured `BASE_URL`; anything else gets
403 `cross_origin` before it reaches the endpoint. The session cookie is `SameSite=Lax`. Scripts
with the bearer token send no `Origin` and are not affected.
