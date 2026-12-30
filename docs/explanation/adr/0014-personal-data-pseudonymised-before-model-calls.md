---
status: current
last_reviewed: 2026-12-30
---

# 0014: Direct identifiers are pseudonymised on our side before any model call

Decision status: accepted, built (change `add-pseudonymisation`), with the owner's decision of
26 December 2026: "Ja bouw maar. Moet wel optioneel zijn." Masking is a per-workspace setting that only
the owner switches; it is **off** by default, so no workspace changes unasked, and offered on the
Masking page and the scan panel. When it is on, everything below applies and fails closed. The measured
result is in [the evaluation](../../reference/eval-2026-12-26-pseudonymisation.md); the site claims
nothing about masking until that evaluation passes.

## Addendum, 30 December 2026: the choice at the model step

The owner (29 December): ingestion without a model first, then the model step; with a cloud model a
choice to mask or not (change `add-ingest-first`). The workspace setting above stays the owner's and
stays the floor. In addition, whoever may scan chooses masking per scan when a full scan or the model
step of an ingested scan starts (`scan.masking_choice`):

- effective masking is the workspace setting **or** the scan's choice; an `off` choice on a workspace
  whose owner switched masking on is refused (`masking_required`), so nobody below the owner lowers it;
- an `on` choice on an instance that cannot mask is refused (`masking_unavailable`) rather than stopping
  the scan later;
- the screen proposes `on` whenever the model is in the cloud and the instance can mask; the API is
  neutral (no choice: the workspace setting), so existing clients do not change;
- an ingest-only scan never calls a model, so it needs no choice; it counts a preview with our own
  recogniser (counts only, `preview: true` in the report), and its detections are cached, so the model
  step does not run the recogniser again.

Whether new workspaces should start with the setting on is still the owner's open question; this
addendum does not change the default.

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

- **The owner's choice per workspace.** `workspace.masking` is `off` or `on`; only the owner changes it
  (audit-logged). An instance that has no masking key or no recogniser refuses to switch it on, rather
  than letting every scan stop.
- **One boundary, before the provider port.** Passages, their labels (a heading path is document text),
  document names and a customer's own standard text are masked when the scan builds its inputs. Every document-derived string a role puts into a
  request is the masked form: passages directly, and quotes and claims that a later role reads (topic
  summaries, comparisons, preparation) by their masked slice, never by the restored original. The
  provider port re-checks every outgoing request (its whole user content, our placeholders blanked) with
  the deterministic layers and refuses a request in which they still find something; that refusal is
  not caught by any fallback. With masking on there is no path to a provider that skips the mask. A
  dictionary term that occurs in our own request text is refused when it is entered, because it would
  make the guard refuse every request. Local steps that send nothing (candidate search, duplicates)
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
- **Recogniser spans are whole words** (a span that starts or ends inside a word is widened to it), lose
  leading numbers, and are dropped when they equal a term of the workspace's never-mask list or of a
  built-in list of generic role and group words (`never-defaults-1`, tuned on two lab companies). Initials
  with a surname ("A.C. van Vos") are a pattern, not left to the recogniser.
- **Model text carried to a later request is confined to its own request**: a placeholder-shaped string
  that request did not carry becomes "[unknown reference]" before it is sent on, so a planted code cannot
  gain a meaning later. Look-alike brackets and dashes, and codes without brackets, count as planted.
  Requirement keys go to the compare role as short aliases (an own standard's key carries its name).
- **Overlapping spans are one placeholder over their union**, typed by the longest span (an earlier
  layer on a tie): a dictionary term inside an e-mail address must not leave the rest of the address.
- **Stable placeholders without a stored list of people.** A placeholder is a type label and a short
  code of ten base32 characters (50 bits) derived from a keyed hash of the normalised value with a
  per-workspace key: `[PERSON-K7Q2XD9M3A]`. Until the KMS port of ADR 0010 exists, the key is derived
  from an instance secret (`MASKING_SECRET`, a Kubernetes Secret) and the workspace id; it is never
  stored or logged. Two values with the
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
  placeholder-shaped string is not guessed. A placeholder of that request that the model returns with
  one or both brackets lost (`PERSON-K7Q2XD9M3A`, `PERSON-K7Q2XD9M3A]`) is restored as well, and counted
  separately, because that is not a guess: the type and all ten code characters must equal a
  placeholder the request carried, character for character, so it is the same keyed code the mask
  issued for that value and nothing is inferred from a near match, a partial code or the context. A
  document cannot supply such a string (unbracketed codes in documents are masked as planted, and
  carried model text is confined), so only the model's own copy of the request's placeholder can match.
  An unbracketed code of a known type that the request did not carry becomes "[unknown reference]" and
  is counted, like a bracketed one.
- **A hyphenated word is not a code** (30 December). An unbracketed code counts as one, in a document or in
  model text, only when its ten characters hold a digit: otherwise `project-management`,
  `email-signatures`, `project-documenten` and the like (a type word, a hyphen, ten letters) were masked as
  planted, and in capitals became "[unknown reference]". About one issued code in 42 has no digit
  ((22/32)^10); it is still restored on an exact same-request match, and a document that holds one without
  brackets is left as written, which is safe because matching it needs the workspace key.
- **Fail loud.** Detection unavailable, a timeout, or a residual hit stops the call; the scan record
  and the screen say why. No silent fallback to fewer layers.
- **Data class.** `customer` requires an instance that can mask (a key secret and a recogniser), or the
  process does not start; whether a workspace masks stays its owner's choice.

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
- A detection service is one more container; without it a masked scan cannot run.
- The dictionary is stored like the rest of a workspace's text: forced row-level security, deleted with
  the workspace, not yet under its own data key (ADR 0010 is not built for any table).
- Changing the dictionary or a detector version changes masked text and so invalidates cached
  answers for the passages it touches. That cost is visible on the next scan.
