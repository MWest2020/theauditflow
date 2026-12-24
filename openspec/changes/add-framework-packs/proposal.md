# Add framework packs and the proven-only site rule

## Why

The owner's mail of 24 December 2026: nothing on the site that is not proven; and can we already test
for ENSIA audits, other standards, the ISO 27001 extensions, SOC 2? A pack may only be named as tested
after it passed an evaluation on synthetic documents, and every claim on the site needs evidence.

## What Changes

- Norm packs in our own words for ENSIA (a selection of BIO2 government measures, the DigiD norms and
  the BIO measures selected for Suwinet), ISO/IEC 27017, 27018 and 27701, and the SOC 2 Trust Services
  Criteria. Public names and numbering only; no text of a standard.
- A framework evaluation: a synthetic set per framework group with gold answers, accepted states and
  thresholds per pack, run with `theauditflow eval` (`kind: framework`), reported per pack.
- A claims table for the site (`docs/reference/site-claims.md`) and a test that fails on a claim sentence
  without an entry; unproven claims removed or labelled planned.

## Impact

- Code: `src/theauditflow/framework_eval.py`, `evaluation.py`, `scripts/site_claims.py`.
- Data: `normpacks/*`, `eval/frameworks/*`.
- Site: `site-src/*` and the pages built from them.
