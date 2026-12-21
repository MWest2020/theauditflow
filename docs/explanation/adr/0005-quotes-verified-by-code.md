---
status: draft
last_reviewed: 2026-12-21
---

# 0005: Quotes are verified by code

Decision status: proposed.

## Context

A finding is useful to an auditor only if it can be traced. A language model can produce a quote that
reads well and is in no document. An instruction to quote exactly is a request, not a guarantee.

## Decision

- The model cites a passage id and quote text. Code normalises both sides (Unicode NFKC; soft hyphens
  and zero-width characters removed; typographic quotes and dashes to ASCII; words hyphenated across
  a line break joined; whitespace collapsed; no case folding) and searches the quote in that passage
  only. The passage must have been part of the request. Length 20 to 600 characters.
- What is stored and shown is the slice of the document's own text at the found offsets, never the
  model's string.
- A quote that fails is dropped and counted in the scan record.
- A proposal of `conform`, or of `minor` or `major` that rests on what a document says, needs at least
  one verified quote. Without one it becomes `not_assessed: quote_unverified`; the screen says the AI
  gave no checkable quote and the auditor decides. The model's rationale stays in the scan record and
  is not shown as a finding.
- A proposal that rests on absence has nothing to quote. It carries how many documents were searched
  and how many could not be read.
- The same rule applies to both sides of a contradiction.

## Rejected

- **Trust the model with a strict prompt.** Unverifiable.
- **Fuzzy matching with a similarity threshold.** Accepts paraphrase as quotation; the threshold
  becomes the thing argued about.
- **Show unverified findings with a warning label.** Labels are read past; in an export they vanish.
- **Search the whole corpus for the quote.** A match in another document would attach the wrong source.

## Consequences

- Verification proves the words are in the document. It does not prove they support the conclusion.
  That is the auditor's judgement, and what the evaluation set measures.
- Poor text extraction (columns, tables, scans) lowers the verification rate. The rate is recorded per
  scan, so the cause is visible.
- A model that paraphrases produces many `not_assessed`. That is a visible quality signal, not a
  silent one.
