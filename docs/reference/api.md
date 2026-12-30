---
status: draft
last_reviewed: 2026-12-30
---

# API

API-first: the screen calls only these endpoints, through a client generated from
`openapi/openapi.json` (committed; `verify.sh` fails when it drifts from the code). Errors are
`application/problem+json` with a stable `code`. Every `/v1` response carries `X-Request-Id`; the
audit log records it.

## Authentication

`AUTH_MODE=oidc`: the login proxy (oauth2-proxy) signs the person in at the identity provider
(authorization code flow with PKCE) and passes the ID token as `Authorization: Bearer <jwt>`. The
API verifies signature (keys from `OIDC_JWKS_URL`), issuer, audience (`OIDC_CLIENT_ID`) and expiry
on every request, and takes the user from `iss` and `sub`. The e-mail address must be in
`ALLOWED_USERS` (the dev user list) and is display only. A user added by e-mail before their first
sign-in is linked to that sign-in only when the token says the address is verified. 401 codes:
`unauthenticated`, `not_allowed`, `identity_conflict`. `AUTH_MODE=password` is for local
development: `POST /v1/session` with the shared password signs in as `demo`.

## Workspaces and roles

A user can be a member of several workspaces, with one role in each. One permission table in code
(`src/theauditflow/identity.py`) says what a role may do; every workspace endpoint names one
permission (`src/theauditflow/api/permissions.py`); a test fails on an endpoint without an entry and
calls every endpoint as every role.

| Permission | owner | consultant | auditor | viewer |
|---|---|---|---|---|
| `read`: overview, scan status | yes | yes | yes | yes |
| `export`: xlsx | yes | yes | yes | yes |
| `decide`: decisions, action changes, primary documents | yes | yes | no | no |
| `scan`: start a scan | yes | yes | no | no |
| `confirm`: confirm or dispute a decision | no | no | yes | no |
| `log`: read the audit log | yes | no | yes | no |
| `manage`: rename, members and roles, organisation style | yes | no | no | no |
| `plan`: the planned audit (date, auditor, scope) | yes | yes | no | no |

No membership in a workspace, or a workspace that does not exist: 404 `workspace_not_found`, the same
answer either way. A role without the permission: 403 `forbidden`, and an audit-log event with
outcome `denied`. A workspace keeps at least one owner (409 `last_owner`).

## Endpoints

`{ws}` is `/v1/workspaces/{workspace_id}`.

| Method and path | Permission | What it does |
|---|---|---|
| `GET /v1/me` | signed in | The user and their workspaces with role; whether they may create one; the sign-out link |
| `POST /v1/workspaces` | signed in | Create a workspace (`name`); the caller becomes owner. On a synthetic-data instance it gets the operator's demo sources |
| `PATCH {ws}` | manage | Rename |
| `GET {ws}/members`, `POST {ws}/members`, `PATCH {ws}/members/{user_id}`, `DELETE {ws}/members/{user_id}` | manage | List; add by e-mail with a role (the person is linked at first sign-in); change role; remove |
| `GET {ws}/events` | log | Audit log, newest first: filters `action`, `actor`, `since`, `until`; pages with `limit` and `before` (the `next_before` of the previous page) |
| `GET {ws}/overview` | read | One payload: standards, dashboard, sources, documents, duplicate groups, landscape, contradictions, triage, preparation, `glance` (the verdict per standard, [readiness rule](glance-rule.md)), `audit_plan`, `style`, the caller's `capabilities` (role and what it may do), links |
| `PUT {ws}/audits/{audit_id}/plan` | plan | The planned audit: `planned_on` (date or null), `auditor_name`, `auditor_org`, `scope_note`. Logged as `audit.plan` |
| `PUT {ws}/style` | manage | `display_name`, `accent` (`#rrggbb` or null for the product colours), `accent_dark` (null: derived). 422 `contrast_too_low` when any pair is below 4.5:1 in either theme; the refusal is logged with outcome `refused` |
| `POST {ws}/style/check` | manage | The contrast pairs of a colour in both themes, without saving |
| `PUT {ws}/style/logo`, `DELETE {ws}/style/logo` | manage | Upload (`content_type` PNG, JPEG or SVG; `data_base64`, at most 200 KB) or remove the logo. SVG is rebuilt from an allowlist; 422 `logo_type`, `logo_unsafe`, `logo_too_large`, `logo_unreadable` |
| `GET {ws}/style/logo` | read | The logo, with its own `Content-Security-Policy: ... sandbox` and `nosniff`; 404 `logo_not_found` |
| `GET {ws}/standards` | read | The workspace's own standards (status, revision, requirements on and in scope) and the starter packs |
| `POST {ws}/standards` | plan | Import an own standard: `file_name`, `content_type`, `data_base64` (at most 5 MB), optional `name`. 201 with the draft list and import notes; 422 `unsupported_type`, `empty`, `no_requirements`, `too_large`, `too_many`, `too_slow`, `unreadable`, `file_unreadable`; 409 `too_many_standards` (50 per workspace) (logged as `standard.import` refused). [Own standards](own-standards.md) |
| `GET {ws}/standards/{standard_id}` | read | One own standard with every requirement; 404 `standard_not_found` (also for another workspace's id). The `text` of each requirement is empty and `text_hidden` true for a role the owner has not opened the text to (see the next row) |
| `GET {ws}/masking`, `PUT {ws}/masking` | read, manage | Masking before the model ([ADR 0014](../explanation/adr/0014-personal-data-pseudonymised-before-model-calls.md)): `enabled`, `available` (this instance has a key and a recogniser), versions, and the dictionary and never-mask list for owner and consultant (empty for the others). Only the owner switches it (`{"enabled": true}`, logged as `masking.setting`); 409 `masking_unavailable` when the instance cannot mask |
| `POST {ws}/masking/entries`, `DELETE {ws}/masking/entries/{entry_id}` | plan | Add a term: `list` (`dictionary` or `never_mask`), `term`, `kind` (a type in capitals, dictionary only), `pattern`, `case_sensitive`, `whole_word`. 422 `invalid_entry` (a bad pattern, a bad type), `term_in_instructions` (the term occurs in our own request text). Events `masking.entry_add` and `masking.entry_remove` name the entry id, never the term |
| `POST {ws}/masking/test` | plan | `{"text": ...}`: the text masked with the current lists (and the recogniser when configured); nothing stored, no model call |
| `GET {ws}/scans/{scan_id}/masking` | read | The scan's masking report: counts only. Also on `GET {ws}/scans/{scan_id}` as `masking` |
| `GET {ws}/requirements/{key}/model-view` | read | What the model saw for the latest scan's finding: the cited passages masked next to the original, computed again from the stored text, the scan's entry ids and the kept recogniser spans; `available` false when those are gone |
| `GET {ws}/norm-text-access`, `PUT {ws}/norm-text-access` | read, manage | Who reads the full text of the workspace's own standards: `readers` = `editors` (owner and consultant, the default) or `all_members`; the answer adds `you_see_text` for the caller. Only the owner changes it (logged as `standard.text_access`). The overview's `question` of an own requirement and the export follow it (`question_hidden`). [Own standards](own-standards.md) |
| `PUT {ws}/standards/{standard_id}` | plan | Save the reviewed list: `name`, `short_name`, `revision` (the one you started from), `requirements` (`clause`, `theme`, `label`, `text`, `documented_information_required`, `included`). 409 `stale_revision`; 422 `invalid_requirements`. Requirements switched off leave the scope |
| `POST {ws}/standards/{standard_id}/activation` | manage | The owner's licence statement: `licence_confirmed: true` and `revision` (the one they looked at) activate it; 422 `licence_not_confirmed`, 409 `stale_revision` |
| `DELETE {ws}/standards/{standard_id}` | plan | Delete it and take it out of the scope; earlier scans keep their answers |
| `GET {ws}/scope`, `PUT {ws}/scope` | read, plan | The audit scope per standard; set it with `items` (`pack`, optional `clauses`; without them every requirement that is on). 422 `unknown_pack` (a draft, or another workspace's standard), `unknown_clause`, `empty_scope`. Logged as `audit.scope` |
| `POST {ws}/audits/{audit_id}/requirements/{key}/decisions` | decide | `state` (`conform`, `minor`, `major`, `unclear_interview`, `not_applicable`, `proposal` to return to the AI proposal, or null for a note alone) and `note`. `not_applicable` needs a note |
| `POST {ws}/audits/{audit_id}/requirements/{key}/confirmations` | confirm | `verdict` `confirmed` or `disputed` (needs a note) on the requirement's effective state |
| `POST {ws}/contradictions/{contradiction_id}/decisions` | decide | `status` `open`, `confirmed` or `dismissed` (needs a note), or null for a note alone |
| `POST {ws}/contradictions/{contradiction_id}/confirmations` | confirm | As for requirements, on the contradiction's status |
| `POST {ws}/audits/{audit_id}/actions/{action_id}/changes` | decide | Change an action's `text` and/or `status` (`open`, `done`, `dropped`) |
| `POST {ws}/documents/{document_id}/primary` | decide | Use this member of a duplicate group as primary from the next scan (scan mode). 422 `not_in_group` for a document without copies or versions |
| `POST {ws}/scans` | scan | Start a scan (scan mode only). Body optional: `mode` `full` (default) or `ingest` (read, dedup, masking preview and estimate, no model call; ends `ingested`), `masking` `on`/`off` for this scan (none: the workspace setting). 202 with the id; 409 `scan_active`, `scans_off` in sample mode, `masking_required` (`off` while the owner's setting is on), `masking_unavailable`, `monthly_budget`, `allowance_exhausted` |
| `POST {ws}/scans/{scan_id}/model` | scan | The model step of the latest scan when it is `ingested`, body `{"masking": "on" | "off" | null}`. 202; 409 `not_ingested`, `not_latest`, `scan_active`, `masking_required`, `masking_unavailable`, `monthly_budget` (no amounts: the month spans workspaces), `over_budget` (the estimate exceeds the budget; the scan stays `ingested`) ([ingest without a model](ingest-without-model.md)) |
| `GET {ws}/scans/{scan_id}`, `GET {ws}/scans/latest` | read | State (`ingested` too), mode, step, progress, per source and per document (with its copy or version group), model calls, tokens, the model step's estimate and the scan's cost at list price (`cost_usd`) |
| `GET {ws}/scans/{scan_id}/chapters` | read | The scan's findings per chapter (a standard's theme), each chapter as soon as all its requirements are triaged: state, basis, rationale and verified quotes. `provisional` is true until the scan has ended `succeeded` or `partial`. No priorities, actions or decisions: those are in the overview after the scan. The scan status counts them in `chapters_ready` and `chapters_total` |
| `GET {ws}/audits/{audit_id}/export.xlsx` | export | Seven-sheet workbook; every cell is text or a number, never a formula |
| `POST /v1/session`, `DELETE /v1/session` | none | Local development sign-in (password mode) and sign-out |
| `GET /healthz`, `GET /readyz` | none | Liveness and readiness |

Requirement keys are `<pack id>:<clause>`, for example `iso27001-2022:A.5.18`.

## Decisions, confirmations and the audit log

Every decision, action change, confirmation and primary choice is a new row in `decision` with the
user's address and id and the time; a trigger refuses UPDATE and DELETE. The newest row that sets a
value is effective; the history comes back on the requirement, contradiction or action. Two flags come
from what a row was made on:

- `evidence_changed` on a requirement: the decision was made on a proposal whose state or quoted
  passages differ from the latest scan's (add-demo auditor-decisions spec).
- `confirmation.state`: `confirmed` or `disputed` by an auditor, `outdated` once the decision changed
  after the newest confirmation, `none` before any.

The audit log (`event`) gets a row for each workspace creation and rename, member change, first
request of a session in a workspace (`workspace.open`), scan start, decision, confirmation, primary
choice and export, and for every refused (403) attempt. It holds codes, ids, the actor and the
request id, never document text, quotes, notes or file names. It is append-only; the worker's
retention job removes events older than `EVENT_RETENTION_DAYS`, and the database refuses to delete
any event younger than 365 days.

## Writes from a browser

A write that carries an `Origin` header must come from the configured `BASE_URL`; anything else gets
403 `cross_origin` before it reaches the endpoint. The proxy's session cookie is `SameSite=Lax`.
