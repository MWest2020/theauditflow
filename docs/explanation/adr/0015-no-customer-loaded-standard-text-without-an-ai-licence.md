---
status: current
last_reviewed: 2027-01-02
---

# 0015: No customer-loaded standard text without an AI licence; own criteria and own questions are fine

Decision status: accepted (owner, 1 and 2 January 2027, issues #52 and #54). Supersedes the part of
[ADR 0012](0012-customer-loaded-standards.md) that made loading the customer's own licensed standard the
main path.

## Context

ADR 0012 assumed that a customer who bought a standard may load its text into the tool. The licence terms
say otherwise ([norm packs](../../reference/norm-packs.md#what-the-licence-terms-say-read-2027-01-01)):

- ISO's licensing and use terms rule out using ISO documents "for prompting or otherwise enabling
  artificial intelligence or similar tools to generate responses", "Regardless of the Licence Type or
  Purpose", unless ISO or a member body grants a specific licence.
- NEN's terms of sale (version 7, October 2026), article 6a, allow AI use of standards only with NEN's
  prior specific written permission; article 6b counts giving them to providers of AI systems as AI use.

The limit binds the buyer, so a customer who loads their copy into Lantri does what the licence forbids,
with us as the means. An internal auditor is in the same position.

## Decision

- **The customer loads their own criteria, not the text of a standard.** The upload, review and
  activation of ADR 0012 stay, for the organisation's own policies, procedures and internal controls, a
  customer's requirements, and frameworks whose licence allows processing by an AI model (an ISO or NEN
  standard only with a separate AI licence from ISO or NEN).
- **The activation confirmation says so.** The owner confirms that the text is the organisation's own, or
  that its licence allows processing by an AI model; the screen says that the text of an ISO or NEN
  standard is not allowed without a separate AI licence.
- **The starter packs are the way to work with ISO and NEN standards**: one question per clause or
  control in our own words, grouped per chapter or theme; no text of the standard anywhere
  ([ADR 0007](0007-norm-packs-without-standard-text.md)). The organisation keeps its licensed copy next to
  the tool, and the auditor judges against the real standard.
- **Own questions per clause, in the organisation's own words, are allowed** and planned (#54).
- **Site, app and docs** say what may be loaded and what not, and call a pack tested only in the scope
  that was measured (the generated status table, `src/theauditflow/pack_status.py`).

## Consequences

- The site no longer invites customers to load their licensed standard; it names own criteria and, as
  planned, own questions per clause.
- The quality of the ISO and NEN packs matters more: they are the product for those standards, so their
  evaluation has to widen (#55) and their wording needs a person's check against a licensed copy.
- Whether a framework's licence allows AI processing stays the customer's statement for what they load;
  for our own packs it is recorded per pack (`licence_check`, #56).

## Rejected

- **Keep "usually not allowed" in the confirmation.** It is not allowed, without a separate AI licence.
- **Drop the upload.** It fits own criteria, customer requirements and frameworks with a permissive
  licence, and internal audits often test against exactly those.
