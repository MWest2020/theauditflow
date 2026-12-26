---
status: draft
last_reviewed: 2026-12-26
---

# 0014: Direct identifiers are pseudonymised on our side before any model call

Decision status: proposed (change `add-pseudonymisation`; nothing built).

## Context

Every role (claims, summarize, compare, select, triage, prepare) sends passages of customer documents
to the model, with the document names. Policies and procedures name people: owners, approvers,
authors, incident reporters, employees in records and minutes, with e-mail addresses, phone numbers
and sometimes home addresses, bank account numbers or citizen service numbers. ADR 0003 keeps that
text inside the EU and out of provider-side retention. It still reaches a processor that does not need
it: whether an access review is done does not depend on who did it, only on whether the same person
did it each time.

The threat model had no row for this (now T21).

## Decision

- **One boundary, before the provider port.** Passages, document names and a customer's own standard
  text are masked when the scan builds its inputs. Every document-derived string a role puts into a
  request is the masked form: passages directly, and quotes and claims that a later role reads (topic
  summaries, comparisons, preparation) by their masked slice, never by the restored original. The
  provider port re-checks every outgoing request with the deterministic layers and refuses a request
  in which they still find something; that refusal is not caught by any fallback. There is no path to
  a real provider that skips the mask. Local steps that send nothing (candidate search, duplicates)
  keep working on the original text.
- **Three layers, in this order** (more specific first, as in the owner's earlier sanitizer tool):
  1. the workspace's own dictionary: literal terms and patterns the customer enters (customer and
     supplier names, internal system names, project codes), always replaced; patterns run on a
     linear-time engine;
  2. patterns with validation: e-mail, phone, IBAN (mod-97), BSN (11-proof), postcode with house
     number, URLs with a personal path segment;
  3. Dutch and English named-entity recognition for person names and addresses, run locally as our
     own service instance, with a never-mask list that applies to this layer only (role titles,
     product names), on whole spans.
- **Stable placeholders without a stored list of people.** A placeholder is a type label and a short
  code of ten base32 characters (50 bits) derived from a keyed hash of the normalised value with a
  per-workspace key held through the KMS port (ADR 0010): `[PERSON-K7Q2XD9M3A]`. Two values with the
  same code in one scan stop the scan (`masking_collision`); at a thousand people in a workspace the
  chance is below one in a billion. The same value gives the same placeholder in every passage and
  every scan of that workspace, so the model can still reason about "the same person" and cached
  answers and selections stay valid on a rescan. The reverse map exists in worker memory during a scan
  only; it can be rebuilt from the stored extracted text (ADR 0004) and the key. It is never sent,
  logged or stored as a table.
- **Restored on our side, per request.** Quotes are verified against the masked passage the model saw
  and stored as the slice of the original text at the mapped offsets (ADR 0005 unchanged in
  substance); a quote that ends inside a placeholder is dropped, not widened. Every other model text
  that is stored or shown (rationale, topic summaries, actions, interview questions) has its
  placeholders restored from the placeholders that were in that request only; any other
  placeholder-shaped string is not guessed.
- **Fail loud.** Detection unavailable, a timeout, or a residual hit stops the call; the scan record
  and the screen say why. No silent fallback to fewer layers.
- **Data class.** `customer` requires masking with all three layers configured, or the process does
  not start. `synthetic` may switch it off, for the masked versus unmasked evaluation only.

## Rejected

- **Rely on the processing agreement and the EU endpoint alone.** Lawful, but the provider still
  receives identifiers it does not need, and the product cannot say it keeps them.
- **Irreversible anonymisation.** Quotes and actions would lose who is meant; the auditor needs the
  original text.
- **Let a model find the personal data.** Sends the data to a model in order to keep it from a model.
- **A hosted anonymisation service run by someone else.** Moves the same text to another processor.
- **Placeholders numbered per scan (`[PERSON-3]`).** Readable, but adding one document renumbers
  people, every masked passage changes, and every cached answer and selection is paid for again.
- **A stored value-to-placeholder table.** A new, concentrated list of every person in the customer's
  documents; the keyed hash makes it unnecessary.

## Consequences

- Pseudonymised text is still personal data for us. Indirect identification (a unique job title, a
  small team, a described event) is not removed. The product may claim which direct identifiers are
  replaced and how often the measurement found one in the model payload, never "anonymous".
- Masking can hurt the audit: a masked word the requirement turns on (a role, a supplier) changes the
  answer. The never-mask list and the evaluation (masked against unmasked, against the run-to-run
  variance baseline) decide whether it ships.
- A detection service is one more container; without it a customer scan cannot run.
- Changing the dictionary or a detector version changes masked text and so invalidates cached
  answers for the passages it touches. That cost is visible on the next scan.
