# Add demo

## Why

There is no product to show yet. The fastest honest proof is one working path on synthetic documents:
connect a Google Drive folder and a Nextcloud share read-only, show what is there, show where two
documents contradict each other, test the set against a small part of ISO/IEC 27001:2022 with a
checkable quote per finding, let the auditor overrule, and export. Contradiction detection is in the
demo because it is what distinguishes the product.

Serves: FO-001, FO-003, FO-006, FO-007, FO-010, FO-012, FO-014, FO-015, FO-016, FO-020, FO-027, FO-030,
NFO-001, NFO-004, NFO-009, NFO-011, NFO-016, NFO-018, NFO-019 (each in demo form; see
`docs/reference/coverage.md`).

## What Changes

- One connector interface with three implementations: Google Drive (service account, `drive.readonly`,
  one folder shared with it as viewer), Nextcloud over WebDAV (dedicated account, read-only share),
  local folder (fallback when neither is reachable).
- Pipeline as one background job: list, fetch, extract with anchors (PDF, DOCX, XLSX, MD, TXT; Google
  Docs and Sheets through export), exact and near duplicates, claims and contradictions, triage.
- Norm pack with 15 requirements of ISO/IEC 27001:2022: clause numbers and our own questions.
- Quotes verified by code; six triage states; auditor decision and note, append-only.
- Export to xlsx. One screen with three questions. API-first: the screen calls only `/v1` endpoints.
- LLM provider port with three implementations: Anthropic API (synthetic data only), Bedrock EU, and a
  deterministic fake so tests and CI need no key.
- A synthetic document set with planted answers, specified in `specs/demo-evaluation/spec.md`.
- One image (api, worker, migrate) and kustomize manifests for the dev cluster, behind a login.

Out of scope, and where it goes:

- Tenancy with row-level security, users, roles, API tokens with scopes, OIDC, secrets port, event log:
  `add-platform-foundation`. The demo has one workspace and one shared login.
- Customer-entered connector settings, OAuth for Google, the SSRF guard, upload, include/exclude screen,
  full coverage report, production backoff, hostile-file sandbox: `add-source-onboarding`.
- Topic clustering and landscape summary, action list, interview questions, PDF, BYOK, MCP, billing,
  Dutch UI: later phases in `docs/reference/roadmap.yml`.

The demo processes synthetic documents only. It is not safe for customer documents and says so on
screen.

## Capabilities

### New Capabilities

- `source-connectors`: connector contract, read-only transport, Drive, Nextcloud, local folder, scan counts.
- `document-intake`: extraction with anchors, metadata, no source file retention.
- `document-dedup`: exact and near duplicates, version differences.
- `contradictions`: claims per document and contradictions between documents.
- `norm-packs`: pack format, the 27001 subset, no standard text.
- `llm-provider`: provider port, three implementations, usage record.
- `triage`: scans, proposals, states, verified quotes, token budget.
- `auditor-decisions`: decisions and notes on findings and contradictions.
- `audit-export`: xlsx export.
- `audit-overview`: the three-question screen.
- `demo-runtime`: shared login, single workspace, job queue, API contract, image, dev manifests.
- `demo-evaluation`: the synthetic document set, expected results, thresholds.

### Modified Capabilities

None.

## Impact

- New code: `src/theauditflow/` (Python), `web/` (TypeScript, no framework), `deploy/`, `normpacks/`,
  `eval/`, `tests/`.
- `verify.sh` runs lint, types, tests with the fake provider, OpenAPI drift check, pack lint, manifest check.
- Needs from the owner before the demo runs in dev: a Google Cloud project with a service account and
  the demo folder shared to it as viewer; a Nextcloud account with a read-only share; an LLM key
  (Anthropic API or Bedrock EU); a database and role on the shared PostgreSQL cluster; a hostname
  under theauditflow.nl; a registry and an image publish workflow (workflow files are outside a
  builder's reach).
