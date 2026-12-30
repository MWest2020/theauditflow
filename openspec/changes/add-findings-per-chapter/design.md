# Design: findings per chapter

- **A chapter is a pack's `theme` within one standard.** It exists for every pack and every own standard.
- **One queue, in chapter order.** The next chapter's requirements may start while the last ones of this
  chapter run, so storing per chapter adds no waiting time and no model call.
- **A chapter is stored in one transaction.** It is ready when all its requirements have a proposal; a
  part of a chapter is never shown.
- **The plan is stored on the scan** (`scan.chapters`) when triage starts, so a scope changed during the
  scan does not change what the running scan reports.
- **Provisional is decided by the API**: true until the scan has ended `succeeded` or `partial`. The
  overview, readiness and export read finished scans only, as before.
- **A retried job** deletes the chapters it stored and starts again; cached model answers make that cheap.
