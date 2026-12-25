---
status: current
last_reviewed: 2026-12-25
---

# Own standard on three fictional companies, 25 December 2026

The [lab](../how-to/own-standards-lab.md) of 24 December ([report](eval-2026-12-24-own-standard.md)) on
the final prompts of 25 December (claims-2, compare-4, triage-4), five runs per company instead of two:
the fictional Nordkade baseline 2.1 imported through the API into a fresh workspace per run, scanned
against the documents of three fictional companies. Provider `claude_cli`, profile `economy`. The gold
answers are those of 24 December, not changed.

The five runs per company were fresh scans (notebook 2) on an earlier comparison prompt, then scanned
again in their own workspaces after compare-4 (`lab.rescan_run`): every unchanged request came from the
workspace's stored answers and only the comparison was asked again. "Tokens per rescan" below is that
comparison; the first scans used 0.63 to 0.84 million tokens each (11.0 million for all fifteen). A last rescan on the final code (two fixes to how duplicate listings are merged, after an independent review) made no model call and gave the same result.

| Company | Requirements | Exact gold state (per run) | Within accepted (per run) | Runs 1 and 2 agree | Contradictions found | Not expected | Tokens per rescan | Passed |
|---|---|---|---|---|---|---|---|---|
| [saas-40](eval-2026-12-25-own-standard-saas-40.md): Fjordline Software B.V., 40 staff, English | 24 | 21 / 21 / 20 / 21 / 21 of 24 | 23 / 23 / 23 / 23 / 23 of 24 | 24 of 24 | 2 of 2 | 0 | 76,366 / 72,580 / 72,912 / 75,038 / 70,806 | yes |
| [municipality](eval-2026-12-25-own-standard-municipality.md): Gemeente Ommerwold, 380 staff, Dutch | 24 | 22 / 20 / 19 / 19 / 20 of 24 | 23 / 23 / 23 / 23 / 23 of 24 | 22 of 24 | 2 of 2 | 0 | 79,439 / 85,630 / 92,297 / 85,602 / 73,447 | yes |
| [manufacturer](eval-2026-12-25-own-standard-manufacturer.md): Brakel Metaalbewerking B.V., 120 staff, Dutch | 24 | 19 / 19 / 19 / 19 / 20 of 24 | 22 / 23 / 23 / 22 / 23 of 24 | 23 of 24 | 1 of 1 (as a minor, see 3) | 1 | 63,928 / 64,176 / 70,118 / 57,509 / 61,033 | yes |
Run-to-run variance per company: [variance report](eval-2026-12-25-variance.md).

## Against 24 December

1. **"Stated as not done" read as unclear: fixed.** Ommerwold 8.3 ("er is geen patchbeleid") and Brakel
   4.1 (an unapproved 2019 draft) are `major` in 5 of 5 runs (24 December: `unclear_interview` in both
   runs). triage-4 has the model quote a passage that says something is not done, with basis `quote`.
2. **Absence of required records becomes major, where the plan said interview: unchanged, and
   systematic.** Fjordline 11.3, Ommerwold 4.3 and Brakel 5.2 are `major` in 5 of 5 runs. The import
   proposes "documented information asked for" for these requirements, so the absence rule lets absence
   be a nonconformity; the customer can untick that flag in the review. Kept as a finding, not a gold
   change.
3. **Brakel's planted contradiction (administrator accounts used for daily work): not listed as a
   contradiction, found as a minor nonconformity.** On 24 December the two claims fell under no common topic. Now both are under
   "Access rights, privileged accounts and access review" and are compared; the comparison does not list
   them because one document sets the rule and the other says it is broken, which its definition calls a
   gap, not a contradiction. Triage reports that gap: requirement 7.4 is `minor` in 5 of 5 runs, quoting
   both passages. The owner decided on 25 December 2026
   ([issue #18](https://github.com/MWest2020/theauditflow/issues/18)): "Ik denk een tegenstrijdigheid is
   technisch een minor tekortkoming." A rule plus a record that it is not followed is a minor
   nonconformity ([ADR 0013](../explanation/adr/0013-a-rule-and-its-breach-is-a-minor-nonconformity.md)),
   so X1 is now a planted lapse (`kind: lapse`): found when triage proposes `minor` for 7.4 quoting both
   documents. Recomputed from the same runs without a model call: found in 5 of 5, and Brakel passes.

## Cost

About 11.0 million tokens for the fifteen first scans and 2.2 million for the two rounds of rescans
(the comparison only), on the development route; at API list prices (EU endpoint,
[cost model](pricing-cost-model.md): EUR 0.33 per million in full scans) about EUR 4.40 in all.
