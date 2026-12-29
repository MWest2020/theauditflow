# Tasks: add-demo

Order matters: 1 to 4 run without any key or external account.

## 0. Sample screen (pulled forward at the owner's request, 2026-12-21)

- [x] 0.1 Synthetic document texts under `eval/demo/documents/text/`; hand-written answers in `eval/demo/sample.yaml`
- [x] 0.2 `GET /v1/overview` in sample mode: quotes verified, priority, actions, counts and order computed by code
- [x] 0.3 Screen with landscape, triage and preparation, sample-data banner; xlsx export of the sample
- [x] 0.4 Sign-in through the cluster's login proxy (`AUTH_MODE=forwarded_user`)
- [x] 0.5 Running on the dev cluster behind the login (homelab PR #138)

## 1. Skeleton and runtime

- [x] 1.1 `pyproject.toml` (uv, Python 3.12+), `src/theauditflow/`, lint, types, tests
- [x] 1.2 Typed configuration from environment; fail at start on missing or contradictory values
- [x] 1.3 Migrations; all tables with `workspace_id NOT NULL`; seed one workspace and one audit
- [x] 1.4 Database helper that takes a workspace id; test that fails on a table without `workspace_id`
- [x] 1.5 Job table, worker loop with lease, retry, progress; close interrupted scans at start
- [x] 1.6 Shared login (session cookie), operator bearer token, auth dependency
- [x] 1.7 `/healthz`, `/readyz`; OpenAPI 3.1 generation, committed copy, drift check
- [x] 1.8 Extend `verify.sh`: lint, types, tests with a PostgreSQL service, drift check

## 2. Connectors

- [x] 2.1 Contract, `Entry`, skip-reason enum, client factory with host and method allow-list
- [x] 2.2 Folder connector
- [x] 2.3 Nextcloud connector: `PROPFIND` depth 1, `GET`, hardened XML parsing, permission check, stop on 401
- [x] 2.4 Drive connector: service-account token source, list, get, export for Docs and Sheets
- [x] 2.5 Retry with `Retry-After`, three attempts
- [x] 2.6 Contract tests against in-process fake servers; test that no request outside the allow-list leaves any connector across the whole suite; test that the client refuses PUT, POST, DELETE, MKCOL, MOVE, COPY, PROPPATCH, LOCK and PATCH on a source host
- [ ] 2.7 `theauditflow preflight`: run `check()` and list ten entries per configured source, against the real services (`--expect` compares each source with the expected file list, 2026-12-22; the run against the real Drive waits for the service account)
- [x] 2.8 Extend `verify.sh` with the connector tests

## 3. Extraction and duplicates

- [x] 3.1 Choose extraction libraries; record licence check in `docs/reference/dependencies.md`
- [x] 3.2 Extractors for PDF, DOCX, XLSX, MD, TXT with anchors; size, zip and XML limits; timeouts
- [x] 3.3 Unreadable and unsupported files get a status and reason
- [x] 3.4 Normalisation `N` with offset map; property tests (idempotent; offsets map back to the slice) (property tests 2026-12-22; they found a soft hyphen splitting a letter from its accent, fixed)
- [x] 3.5 Exact groups, near groups, primary selection, difference list by anchor (the choice of another primary, applied at the next scan: 2026-12-22)
- [x] 3.6 Test: no file bytes in any table after a scan of the synthetic set
- [x] 3.7 Extend `verify.sh` with extraction and dedup tests

## 4. Analysis with the fake provider

- [x] 4.1 Provider port, fake provider, configuration rules, `llm_call` record
- [x] 4.2 Pack loader and lint; full packs `normpacks/iso27001-2022/` (120) and `normpacks/iso9001-2015/` (53); demo scope 15 + 12 in `eval/demo/sample.yaml`
- [x] 4.3 Quote verifier
- [x] 4.4 Claims and contradiction steps with the acceptance rules
- [x] 4.4a Landscape step: documents per topic, statements tied to claims, silent topics
- [x] 4.5 Triage step: candidates, schema, state rules, budget, partial scans
- [x] 4.5a Priority rule, one table-driven function with a test per row
- [x] 4.6 Decisions on requirements and contradictions; effective state; changed-since-decision flag (flag `evidence_changed` 2026-12-22)
- [x] 4.6a Preparation step: actions by rule, proposed texts, questions per role; append-only changes; behaviour when the auditor overrules
- [x] 4.7 Tests for every scripted misbehaviour of the fake provider
- [ ] 4.8 Extend `verify.sh`: pack lint, model-id literal check, analysis tests

## 5. Synthetic set

- [x] 5.1 Write the twelve files of `specs/demo-evaluation/spec.md` under `eval/demo/documents/`, with a build script for the PDF, DOCX and XLSX forms
- [x] 5.2 `eval/demo/expected.yaml`
- [x] 5.3 Fake-provider script for the set; end-to-end test with exact expected results
- [x] 5.4 `theauditflow eval`: run against a real provider, write `docs/reference/eval-<date>.md` with results per threshold
- [x] 5.5 Extend `verify.sh` with the end-to-end test

## 6. Real providers

- [x] 6.0 Claude Code implementation (`claude_cli`), first; refuses to start in the container image or unless `DATA_CLASS=synthetic`
- [x] 6.1 Anthropic API implementation; refuses to start unless `DATA_CLASS=synthetic` (`llm/anthropic_api.py`; masked round trip in `docs/reference/eval-2026-12-29-masking-roundtrip.md`)
- [ ] 6.2 Bedrock implementation with EU region check
- [x] 6.3 Run the evaluation; iterate prompts until the thresholds hold; commit the results page (claude_cli, three rounds, `docs/reference/eval-2026-12-22.md`)
- [ ] 6.4 Extend `verify.sh` with the start-up rule tests

## 7. Export and screen

- [ ] 7.1 xlsx export with seven sheets; formula-injection test using the planted document
- [x] 7.2 `GET /v1/overview`
- [ ] 7.3 `web/`: types generated from `openapi/openapi.json`, one page with landscape, triage and preparation, decision form, action form, export link, synthetic-data banner
- [ ] 7.4 Check that `web/` makes no call outside the generated client; click-count test for the eight core actions
- [ ] 7.5 Extend `verify.sh` with web build, the call check and export tests

## 8. Image and dev deployment

- [x] 8.1 Dockerfile: non-root, read-only root filesystem, three entrypoints, `web/` build included
- [ ] 8.2 `deploy/base`, `deploy/dev`
- [x] 8.3 Manifest check: digest-pinned images, no Secret data, `runAsNonRoot`
- [ ] 8.4 `docs/how-to/deploy-dev.md` with the owner's steps: service account and shared folder, Nextcloud account and share, provider key, database role, hostname, registry, publish workflow
- [ ] 8.5 Place the synthetic set in the Drive folder and the Nextcloud share as specified; run `preflight`
- [ ] 8.6 Demo walkthrough in dev; record it in `docs/how-to/run-the-demo.md`
- [ ] 8.7 Extend `verify.sh` with the manifest check

## 9. Docs

- [ ] 9.1 `docs/reference/api.md`, `docs/reference/connectors.md`, `docs/reference/norm-packs.md` (api and norm-packs written 2026-12-22)
- [ ] 9.2 Update `docs/reference/roadmap.yml` `done_means` with evidence
- [ ] 9.3 Extend `verify.sh`: every docs page has front matter
