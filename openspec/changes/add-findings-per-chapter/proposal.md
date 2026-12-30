# Add findings per chapter during a scan

## Why

Issue 14, from the owner's request of 24 December 2026: automatic triage "per hoofdstuk zodra het klaar
is" (per chapter as soon as it is ready). A scan stored its triage in one go at the end of that step, so
nobody could read a finding while the rest still ran.

## What Changes

- The worker takes the requirements chapter by chapter (a standard's `theme`) and stores a chapter's
  proposals together as soon as the last one is there.
- `GET {ws}/scans/{scan_id}/chapters` returns the chapters with their findings; the scan status counts
  the chapters that are ready. The page's existing two-second poll drives both.
- The scan panel on the dashboard shows the chapters, marked provisional while the scan runs.
- The overview and the dashboard say that their figures are from the last finished scan.

## Out of scope

- Priorities, actions, interview questions and decisions on provisional findings: they need the whole scan.
- Claims about this on the product site.
- A push transport: polling is enough for steps that take seconds to minutes.

## Impact

- Code: `analysis/pipeline.py`, `worker/scan.py`, `store.py`, `api/`, migration `0014_scan_chapters.sql`, `web/`.
- Checks: `verify.sh` builds the page before the tests and runs one test in a headless browser (Playwright, development only).
