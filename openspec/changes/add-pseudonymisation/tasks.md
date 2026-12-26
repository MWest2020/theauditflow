# Tasks: add-pseudonymisation

Decided 26 December 2026 by the owner ("Ja bouw maar. Moet wel optioneel zijn."): built as a per-workspace
setting, off by default. Group 1 needs no customer data and no new service.

## 1. Measurement first (gold set and harness, no product change)

- [ ] 1.1 Planter: at least 300 values per type and 1,000 person names from a held-out name source (particles, initials, bare surnames, line breaks), test BSNs (11-proof) and IBANs (mod-97), at recorded offsets in the three lab companies' documents and names; gold JSONL; checks of spans, proofs and list overlap; one company marked held out
- [ ] 1.2 Label the names the writer role already wrote, once, into the same gold
- [ ] 1.3 Span-leak counter on masked passages and a payload-leak counter on captured requests (recording fake provider), per type and layer, Wilson interval, printing no value
- [ ] 1.4 Baseline: leaks with masking off (expected: all), so the harness is shown to see them
- [ ] 1.5 verify.sh: the planter checks and the leak counter on a small synthetic fixture

## 2. Masking core

- [x] 2.1 `masking/` with the `Detector` port; dictionary layer (RE2 for patterns); pattern layer ported from Wordsworth `detectors.py` (MIT, attribution in docs/reference/dependencies.md); overlap rules; never-mask list on the recogniser layer only
- [x] 2.2 Placeholders (ten base32 characters) from HMAC with the per-workspace masking key through the KMS port; `masking_collision`; `PLACEHOLDER_LIKE`
- [x] 2.3 Offset map masked to original; quote verification on masked text, stored slice from the original, a quote cutting a placeholder dropped; property test of ADR 0005 under masking
- [x] 2.4 Restoration per request of rationales, summaries, explanations, actions and interview questions; unknown placeholder handling; later roles built from masked quote slices
- [x] 2.5 Guard at the provider port (layers 1 and 2, document-derived slots), `MaskingRefused` outside `LlmError` so no fallback catches it, reason `masking_refused`
- [x] 2.6 Scan inputs built from masked passages and names; start-up check of the data class
- [x] 2.7 verify.sh: unit and property tests, the guard and selection-fallback tests, a full fake scan of the demo set in which no captured request of any role holds a gold value

## 3. Recogniser service

- [x] 3.1 Licence check of the spaCy model and the GLiNER weights for commercial use; dependencies page
- [ ] 3.2 OpenAnonymiser Light image built unmodified from its source, own instance, network policy (only the worker may reach it, no egress), resource limits
- [x] 3.3 Adapter with timeout, one retry, offset correction for leading whitespace, `masking_unavailable`; detection spans (no text) kept per passage hash and detector version, and per scan for the "what the model saw" view
- [x] 3.4 verify.sh: adapter tests against an in-process stub (offsets, whitespace, timeout, invalid offsets)

## 4. Customer controls

- [x] 4.1 Migration: dictionary and never-mask list, encrypted, forced row-level security, deleted with the workspace; audit-log events without values
- [x] 4.2 API `/v1/workspaces/{id}/masking/` (dictionary, never-mask, test field, report per scan, what the model saw); OpenAPI; roles
- [x] 4.3 Masking page, report in the scan view (the export: not yet), "what the model saw" per finding
- [x] 4.4 verify.sh: API tests for roles, isolation, no values in report or events, OpenAPI drift

## 5. Evaluation and claim

- [ ] 5.1 Span leaks once on the gold set with the real recogniser (held-out company separately); payload leaks over five full scans; over-masking on the gold and framework sets
- [ ] 5.2 Nine packs and three lab companies, five masked and five unmasked runs side by side, paired comparison with a bootstrap interval; quote verification rate
- [ ] 5.3 Cost and time on the real-size set at 250 documents, first scan and rescan with 5 % changed
- [ ] 5.4 Report `docs/reference/eval-<date>-pseudonymisation.md`; threat model T21 and T22 updated to the controls that exist
- [ ] 5.5 Only if 5.1 to 5.3 pass: site claim with a claims row and the report as evidence; roadmap item done with that evidence
- [ ] 5.6 verify.sh: the site test covers the new claim row
