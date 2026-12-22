---
status: current
last_reviewed: 2026-12-22
---
# The readiness rule (overview)

The first screen answers one question per standard: is the organisation in control, as far as the
documents and the decisions recorded here show? Three answers: **In control**, **Not yet**,
**Unknown**. This is audit readiness, not a certificate and not a statement of compliance; the
auditor decides at the audit. Only the requirements in the audit's scope count (a subset of each
standard).

The rule is code (`src/theauditflow/analysis/glance.py`, `RULE_VERSION = "1"`), returned with every
overview as `glance`, and tested condition by condition (`tests/test_glance.py`). Changing it means
changing the version, the code, this page and the tests together.

## In control

A standard is **In control** only when all six conditions hold:

1. No open major gap (effective state `major`).
2. Every must-have requirement is covered. Must-have: the requirement asks for documented
   information. Covered: `conform`, or `not_applicable` with a note.
3. No open contradiction between documents touches a requirement of the standard (status not
   `dismissed`).
4. Nothing unclear or not assessed (`unclear_interview` or `not_assessed`).
5. Every requirement has a person's decision, not only a proposal.
6. No decision disputed by the auditor (a current `disputed` confirmation).

Minor gaps do not block the verdict; they are counted and shown. When the auditor has not reviewed
anything, condition 6 holds but the screen says so instead of showing a plain tick.

## Unknown

No assessment yet (no finished scan, or nothing in scope), or more than 20% of the requirements in
scope could not be assessed (`not_assessed`).

## Not yet

Every other case. Each failing condition carries its count and a link to exactly the requirements or
contradictions behind it (`target`, a list view with filters such as `state=major` or `keys=...`).

## The organisation

The organisation's verdict is the worst of its standards: Not yet before Unknown before In control.

## Numbers beside the verdict

Per standard: covered of in scope, minor gaps, decided by a person, confirmed by the auditor, and
the auditor's disputed, outdated and not yet reviewed counts (used on the Audit page).
