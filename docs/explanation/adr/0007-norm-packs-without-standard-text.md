---
status: draft
last_reviewed: 2026-12-21
---

# 0007: Norm packs carry clause numbers and our own questions, never standard text

Decision status: proposed.

## Context

FO-012 wants built-in standards. The texts of ISO, NEN and VCA publications are under copyright; the
publishers' licence terms restrict reproduction, and ISO's terms prohibit using its publications with
AI systems. This repository is public.

## Decision

- A norm pack is a data file, versioned, with its own licence note: per requirement a clause number, a
  short label and a question in our own words, a flag whether documented information is required, and
  search terms.
- Literal text of a standard is never in the repository, never sent to a model, never shown on screen
  or in an export. The pack schema has no field for it and caps the length of labels and questions.
- Packs are loaded from a directory, so a pack can be distributed and licensed apart from the code.
- Each pack names the person who checked its wording and flags against a licensed copy.
- Order: a 15-requirement subset of ISO/IEC 27001:2022 for the demo; then the full 27001:2022 and
  ISO 9001:2015; ISO 14001, NEN and VCA later.

## Rejected

- **Embed the standard text for better prompts.** Not licensed, and not allowed for AI use.
- **Let the model recite the requirement from its training.** Unverifiable wording presented as the
  standard, and the same rights problem by another route.
- **Ask each customer to upload their licensed copy and send it to the model.** The AI-use restriction
  applies to their copy as well.

## Consequences

- Users need their own copy of the standard next to the tool. The screen says so.
- Quality depends on how well our questions capture each requirement. That is domain work by an
  auditor, not something code review can verify.
- A lint can check structure and length. It cannot detect a sentence copied from a standard; the named
  reviewer is the control.
- Whether close paraphrase at the scale of a full standard is acceptable to the publishers is a legal
  question the owner must settle before the full packs ship.
