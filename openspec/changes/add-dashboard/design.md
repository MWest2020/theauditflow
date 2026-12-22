# Design: dashboard

The full information architecture, route table, visual system, wireframes, accessibility and print
rules are in `docs/explanation/dashboard-design.md`. This page records the decisions that bind code.

## Decisions

- **The API decides, the screen renders.** Readiness, tile values, tones, targets, blocker ranking,
  coverage strips and drill-down links are computed in `sample/overview.py` (later: the scan
  pipeline). The screen maps `target.view` and `target.params` to a hash route and filters lists by
  exact field values; it never counts, ranks or scores.
- **Readiness** = requirements in scope that are covered by a verified quote or marked not applicable,
  and that no open contradiction touches, over all requirements in scope. Shown as a number with the
  formula in words and its parts; no traffic-light colour, because there is no calibrated threshold.
- **Requirement keys** are `<pack id>:<clause>`; clause 9.2 exists in both standards.
- **Decisions** are rows in an append-only log; the newest row with a value is effective. A requirement
  decision `proposal` returns to the AI proposal (undo without deleting). `not_applicable` and a
  dismissed contradiction need a note. The log is in memory in sample mode; the overview says so in
  `capabilities.decisions_kept`. The database log of `add-platform-foundation` keeps the interface.
- **Writes from a browser** must carry our own origin (`BASE_URL`); the session cookie is SameSite=Lax.
- **Roles**: `view=auditor|director` in the route; it changes order and wording, not data or rights.

## Risks

- In-memory decisions vanish on restart; acceptable for a demo with one presenter, stated on screen.
- The print layout relies on browser print; checked by a print-media screenshot, not by a PDF engine.
