---
status: draft
last_reviewed: 2026-12-21
---

# 0006: Triage states, the absence rule, and auditor authority

Decision status: proposed.

## Context

FO-014 names four classes. An ISO/IEC 27001 audit works with a Statement of Applicability, so "not
applicable" must exist. Runs fail, budgets run out, quotes fail verification; presenting such a
requirement as assessed would be false. Many requirements do not demand a document: that none was
found says where to ask, not that the organisation fails.

## Decision

- States: `conform`, `minor`, `major`, `unclear_interview`, `not_applicable`, `not_assessed` (with a
  reason code: `failed`, `budget_exhausted`, `quote_unverified`, `no_readable_documents`).
- The model may propose the first four. `not_applicable` comes only from an auditor decision with a
  justification. `not_assessed` is set by code.
- **Absence rule.** No evidence in the documents gives `unclear_interview`, unless the norm pack marks
  that requirement as requiring documented information; then absence may be `minor` or `major`.
  Code applies the rule; the model's own grading of absence is overridden.
- AI output is a proposal. Auditor decisions and notes are separate rows, insert-only, with actor and
  time. The effective state is the latest decision, otherwise the current proposal, and its origin is
  always shown.
- A new scan adds proposals. It never changes or hides a decision. When the new proposal differs from
  the one a decision was made on, the decision is marked "evidence changed since decision".

## Rejected

- **Only the four states of the sheet.** Forces failures and exclusions into a false class.
- **Let the model propose `not_applicable`.** Applicability is the organisation's and auditor's
  decision, and a proposal would anchor it.
- **Treat every missing document as a nonconformity.** Produces long lists of false findings and
  misreads the standards.
- **Let a re-run replace overridden findings.** Destroys the auditor's work and the trail.
- **Editable decisions.** An audit trail that can be edited is worth as much as the editor's discipline.

## Consequences

- Reports show two columns, proposal and decision, everywhere.
- The documented-information flag in the pack carries weight and must be checked against a licensed
  copy of the standard by a competent person.
- The split between `minor` and `major` from documents alone is weak evidence; the evaluation accepts
  either where a document review cannot tell.
