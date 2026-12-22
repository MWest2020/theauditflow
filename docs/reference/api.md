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
| `GET /v1/audits/{audit_id}/export.xlsx` | Seven-sheet workbook; every cell is text or a number, never a formula |
| `POST /v1/session`, `GET /v1/session`, `DELETE /v1/session` | Shared demo login (password mode only) |
| `GET /healthz`, `GET /readyz` | Liveness and readiness |

Requirement keys are `<pack id>:<clause>`, for example `iso27001-2022:A.5.18`; a clause number alone
is ambiguous because clauses 4 to 10 share their numbering across standards.

## Decisions are append-only

Every decision and action change is a new row with actor and time; nothing is changed or removed.
The newest row that sets a value is effective, and the full history comes back on the requirement,
contradiction or action (`decisions`, `changes`). In sample mode the rows are kept in memory and are
lost when the service restarts; `capabilities.decisions_kept` says `memory`. The database log of
`add-platform-foundation` keeps the same interface.

## Writes from a browser

A write that carries an `Origin` header must come from the configured `BASE_URL`; anything else gets
403 `cross_origin` before it reaches the endpoint. The session cookie is `SameSite=Lax`. Scripts
with the bearer token send no `Origin` and are not affected.
