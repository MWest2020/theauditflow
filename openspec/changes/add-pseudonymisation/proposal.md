# Add pseudonymisation: direct identifiers never reach the model

## Why

Today every model role receives passages of customer documents and their file names as they are. The
documents name people, with e-mail addresses, phone numbers and sometimes addresses, bank accounts or
citizen service numbers. ADR 0003 keeps the text in the EU and out of provider-side retention; it does
not keep identifiers away from a processor that has no need for them. The threat model had no row for
it. The owner (chat, 26 December 2026) sees this as a reason to choose the product: personal data is
replaced on our side before any text goes to the model, and the customer can see and steer what was
replaced.

## What Changes

- **Masking before every model call** (ADR 0014). Passages, document names and the text of a
  customer's own standard are masked when a scan builds its inputs; every role sees the masked text.
  Three layers: the workspace dictionary (literal terms and patterns the customer enters, always
  replaced), validated patterns (e-mail, phone, IBAN, BSN, postcode with house number, URLs with a
  personal path segment), and local named-entity recognition for person names and addresses, with a
  never-mask list for that layer.
- **Stable placeholders** (`[PERSON-K7Q2XD9M3A]`, `[EMAIL-3FJ9WA0P2C]`) from a keyed hash per
  workspace, so the same person is the same placeholder in every passage and every scan, without a
  stored list of people.
- **Restoration on our side.** Quotes are verified against the masked passage and stored as the
  original slice (ADR 0005 keeps its guarantee); rationales, summaries, actions and interview questions
  are restored before they are stored, each from the placeholders of its own request. Later roles that
  read earlier results get the masked forms, never the restored text.
- **A guard at the provider port** re-checks every outgoing request with the deterministic layers and
  refuses it on a hit. Detection unavailable means no model call, stated on screen.
- **What the customer sees and controls:** a dictionary editor with a never-mask list and a test field,
  a masking report per scan (counts per type, per dictionary entry, per document; no values), and a
  "what the model saw" view per finding.
- **Measurement before any claim:** a gold set of planted personal data in the three lab companies'
  documents (one company held out); leak rate at span level and in the captured requests; audit quality
  masked against unmasked, run side by side, for the nine framework packs and the three lab companies;
  cost and time for 250 documents.
- Threat model row T21 (and T22, placeholder spoofing); site wording only after the evaluation passes.

## Out of scope

- Indirect identifiers (job titles, team sizes, described events). They stay; the claim says so, and
  names only "direct identifiers" as replaced, never "personal data" as a whole.
- Special categories beyond what the patterns and the recogniser find (health, union membership in
  free text). Measured for over- and under-detection later, not promised.
- OCR: scanned PDFs are already unreadable and never sent.
- Masking for the `claude -p` development route on synthetic data; it may run either way.
- Masking what the customer sees: the screen and the export show the original text.
- Changing the provider rules of ADR 0003.

## Impact

- New: `src/theauditflow/masking/` (dictionary, patterns, recogniser adapter, placeholders, offset map,
  residual guard), a recogniser service in the deployment (own instance, own namespace), migration for
  the workspace dictionary and never-mask list, API `/v1/workspaces/{id}/masking/…`, a Masking page.
- Changed: scan input building (`worker/scan.py`), quote verification (`analysis/quotes.py`, offset map
  composed with the normalisation map), the provider port guard, the start-up check of the data class.
- Docs: ADR 0014, threat model T21 and T22, configuration, dependencies (recogniser models and their
  licences), data model, API, site claims; an evaluation report in `docs/reference/`.
- Serves NFO-007 (GDPR), NFO-006 (EU processing), NFO-005 (audit log of masking changes), FO-015
  (quotes still verified), FO-022 (applies to customer keys as well).
