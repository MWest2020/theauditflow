# Add dashboard

## Why

The owner's verdict on the first screen (2026-12-21): good, but it must follow the dashboard
principle. An auditor or a director signs in and sees where they stand; to go further they click the
tile and continue, one step at a time. Below that sit analysis (landscape, triage, interviews and
gaps) and reporting with drill-down to the evidence. The demo must show ISO 9001 and ISO/IEC 27001
side by side.

Serves: FO-009, FO-015, FO-016, FO-017, FO-018, FO-020, FO-030, NFO-015, NFO-018, NFO-019.

## What Changes

- Three levels on one page application: **Dashboard** (KPI tiles, readiness, coverage per standard,
  top blockers) → **Analysis** (landscape, triage, interviews and gaps) → **Detail and reporting**
  (requirement, document, contradiction, topic, printable report, xlsx export). Every tile is one link.
- Auditor and director views of the same data: a view preference, not a permission.
- `GET /v1/overview` carries a `dashboard` block computed by the API: readiness score with its formula
  in words, tiles with tone and target, ranked blockers, per-standard coverage strips, and drill-down
  links (requirements citing the same documents, the same clause in the other standard, every quote
  per document with what uses it).
- Auditor decisions on requirements and contradictions, and action changes, through
  `POST` endpoints; append-only, newest effective. In sample mode the log is kept in memory.
- A printable report (A4) with the sample-data notice and the scope note on every page.
- Design: `docs/explanation/dashboard-design.md`.

Out of scope, and where it goes: persistent decisions and named users (`add-platform-foundation`);
start-a-scan button and the before-first-scan state (scan pipeline in `add-demo`); comparison between
scans (phase 6); PDF generation on the server (phase 8); ISO 9001:2026 (phase 4).

## Capabilities

### New Capabilities

- `audit-dashboard`: dashboard, analysis and detail levels, roles, decisions on screen, report.

### Modified Capabilities

None. `audit-overview` in `add-demo` (one screen, three parts) is met by the analysis level; its
click-count and tablet requirements apply unchanged.

## Impact

`src/theauditflow/api/schemas.py`, `sample/overview.py`, `api/app.py`, new `decisions.py`;
`web/src/*`; `openapi/openapi.json`; tests `test_sample.py`, `test_decisions.py`.
