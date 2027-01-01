---
status: draft
last_reviewed: 2027-01-02
---

# 0012: The customer loads their own standard; our packs are starters

Decision status: proposed (owner's mail of 24 December 2026: "een klant moet zijn eigen normen inladen").
**Partly superseded** on 2 January 2027 by
[ADR 0015](0015-no-customer-loaded-standard-text-without-an-ai-licence.md): a customer may not load the
text of an ISO or NEN standard without a separate AI licence, so loading your own criteria, not your
licensed standard, is what the upload is for, and the starter packs are the way to work with ISO and NEN
standards. The mechanics below (import without a model, review, activation, isolation, deletion) stand.

## Context

[ADR 0007](0007-norm-packs-without-standard-text.md) keeps every text of a standard out of the product:
our packs carry clause numbers and our own questions. That works for a demo, but not as the main path:
standards change edition, sectors and customers have their own frameworks, and we cannot buy (or keep
current) every edition of every standard. The customer already holds the licence for the standard they
are audited against.

## Decision

- **Bring your own standard is the main path.** The customer uploads the norm document they hold a
  licence for into their own workspace. Its requirement structure is read without a model
  (`src/theauditflow/packs/importer.py`); the customer checks and edits the list and activates it.
- **The customer's text stays in their workspace.** It is stored only in the tenant tables
  `own_standard` and `own_requirement` (forced row-level security), never in a shared pack or this
  repository, and deleted with the workspace. The uploaded file is not kept (ADR 0004).
- **It reaches the model only during that customer's own scan**, as the requirement text of a triage,
  select or prepare request. Activation therefore needs the customer's confirmation that their licence
  allows this use, including processing by the model provider. For ISO and NEN standards this is usually
  not the case (ISO's terms exclude use with AI systems); the screen says so, and the customer can
  replace the text with their own wording before activating.
- **ADR 0007 still holds for everything we publish**: the packs in `normpacks/` are starter packs,
  examples in our own words, and carry no text of a standard.

## Consequences

- The model request for an own requirement is introduced as "Requirement text (the organisation's own
  standard)", not as "Question"; the requests for our own packs are unchanged, so their cached answers
  and evaluations stay valid.
- Deleting or editing an own standard after a scan leaves that scan's answers in the database; the
  overview no longer lists requirements that are gone.
- Whether a customer's licence allows AI processing is the customer's statement, not our check. The
  confirmation is recorded with name and time.

## Rejected

- **We buy and maintain the standards.** Version differences, cost, and the licences do not allow
  redistribution to customers anyway.
- **A model reads the norm document to extract requirements.** It would send the whole text to a model
  before the customer has checked anything; numbers and headings are enough to find the structure.
