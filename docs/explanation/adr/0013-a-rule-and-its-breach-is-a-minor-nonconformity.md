---
status: current
last_reviewed: 2026-12-25
---

# 0013: A documented rule and a record of its breach is a minor nonconformity, not a contradiction

Decision status: accepted (owner's mail of 25 December 2026, on
[issue #18](https://github.com/MWest2020/theauditflow/issues/18): "Ik denk een tegenstrijdigheid is
technisch een minor tekortkoming.").

## Context

The comparison step lists contradictions: two documents that set different values for the same rule,
so that both cannot be followed at once. A third case looks like one: a rule in one document (admin
accounts are never used for daily work) and a record in another showing that the rule is not followed
(the production manager works daily with an admin account). The comparison prompt (compare-4) calls
that a gap, reported elsewhere; triage (triage-4) proposes `minor` when "a document shows a lapse" in
the element the question asks about, and quotes both passages. The lab planted such a pair at Brakel
Metaalbewerking as a contradiction, so the evaluation counted it as missed in every run although triage
reported it as a minor nonconformity in every run.

## Decision

- **In audit terms, a documented rule plus a record that it is not followed is a minor
  nonconformity**: the requirement is covered in part, the rule exists and its implementation lapses.
  It is not a contradiction between documents, because there is no second rule; the auditor does not
  have to choose which document holds.
- **The product keeps reporting it through triage**: the comparison does not list it (compare-4,
  unchanged); triage proposes `minor` for the requirement whose subject is the rule, quoting the rule
  and the record (triage-4, unchanged). The auditor sees both quotes on that requirement and can raise
  or lower the state (ADR 0006).
- **Evaluations count it as found that way**: a planted contradiction marked `kind: lapse` in a gold
  set is found when a listing with its pair of documents exists, or when triage proposes `minor` for one
  of its requirements with quotes from both of its documents (`framework_eval.lapse_hit`, used by the
  framework evaluation and the lab).

## Rejected

- **List it as a contradiction too** (change the comparison definition). Two listings for one finding,
  and every plan-versus-record gap (a yearly audit planned, none held) would become a contradiction an
  auditor has to resolve between documents, which it is not.
- **Keep counting it as a missed contradiction.** The product reports the right finding; the
  evaluation would fail it for a name.

## Consequences

- No prompt changed, so stored answers and earlier evaluations stay valid; the Brakel lab result was
  recomputed from the kept runs without a model call and passes (7.4 `minor` quoting both documents in
  5 of 5 runs).
- A `major` with both quotes does not count as found: the decision names a minor nonconformity, and a
  document review cannot tell a lapse from a missing rule unless the state says so.
- Gold sets name such pairs `kind: lapse` ([framework evaluations](../../reference/framework-evals.md)).
