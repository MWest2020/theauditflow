# Design: pseudonymisation before every model call

> Owner's decision, 26 December 2026: build it, optional. Masking is a per-workspace setting the owner
> switches, off by default; when on, everything below applies and fails closed. Changes from this design
> made while building: passage labels are masked too (the guard found heading text in the `anchor`
> attribute); overlapping spans are merged into one placeholder over their union instead of the earlier
> layer winning (a partial overlap left half an e-mail address); the guard reads the whole user content
> with our placeholders blanked, and a dictionary term found in our own request text is refused when it
> is entered; the workspace key is derived from an instance secret until the KMS port exists; `MASKING`
> as a process setting is replaced by the workspace setting.

## Context

The scan builds `DocInput`s with passages (at most 6,000 characters each) and a name per document.
Six roles put passage text and document names into `LlmRequest.user_content`; the system prompts hold
our own text only. Extracted text is kept by default (ADR 0004), quotes are verified by code against
the passage they cite (ADR 0005), model answers and selections are cached by request content, so an
unchanged rescan costs nothing. ADR 0003, 0009 and 0010 apply.

Prior work by the owner that this design takes concepts from (no code copied unless stated):

- A sanitizer for files sent to external AI tools: ordered literal, pattern and built-in rules,
  specific before generic; the same rules for contents and file names; a report of labels and counts
  that never prints the matched value; a verification pass over the output that fails on a remaining
  forbidden pattern; stable pseudonyms per run on its roadmap.
- Wordsworth's de-identification pipeline (MIT): validated deterministic detectors (BSN 11-proof, IBAN
  mod-97, Dutch postcode with a post-box exception), a local recogniser service as a second layer,
  allow and deny lists against over-detection, keyed stable pseudonyms, a gold-set evaluation that
  counts *leaks* (gold entities no detection overlaps) per layer, and "no silent fallbacks".
- OpenAnonymiser Light (EUPL-1.2): Presidio with spaCy `nl_core_news_lg` and the GLiNER PII model,
  behind `/api/v1/analyze`, which returns entity types and offsets.

## Goals / Non-Goals

Goals: no direct identifier from a customer document in any model request; the audit answer as good
as unmasked within run-to-run variance; quotes still exact; the customer can steer and see the mask;
every failure visible.

Non-goals: anonymity; removing indirect identifiers; masking on screen or in exports.

## Decisions

### Where the mask sits

Masking runs once per passage when the scan builds its inputs, after extraction and before claims.
A `MaskedPassage` carries the masked text, the original text and an offset map. Every role is built
from masked passages and masked document names, so the six call sites do not each need a mask.

Later roles read earlier results: summarize and compare read claims with their quotes, prepare reads
the triage quotes. Those quotes are stored as original slices (ADR 0005), so a role that took them as
stored would send the original text, including names only the recogniser found, past a guard that
does not re-run the recogniser. Rule: a request is built only from masked forms. A stored quote carries
its passage and offsets; the request uses the masked slice for those offsets from the passage's offset
map. A test builds every role's request after a fake scan and finds no gold value in any of them.

Local steps that send nothing (`candidates`, duplicates, topic grouping, a future pre-filter) work on
the original text on both sides: query and passages.

The provider port gets a guard in front of every real provider: it runs layers 1 and 2 (dictionary
and patterns, which are cheap and deterministic) over `user_content`, ignoring issued placeholders. A
hit raises `MaskingRefused`, which, like `BudgetExhausted`, is not an `LlmError` and so is never
caught by the fallbacks (the select role's "keep the first candidates when a part fails" would
otherwise carry on); the item it served becomes `not_assessed: masking_refused` and the scan record
counts it. The guard reads only the document-derived slots of the request (passages, names, quotes,
own-standard text), not our own prompt scaffolding. Layer 3 is not re-run in the guard; its
coverage comes from the evaluation, not from the guard. This is the sanitizer's verification pass.

The fake provider sits behind the same guard, so the tests exercise it.

### Layers and precedence

1. **Workspace dictionary.** Entries: literal term or pattern, a type label (`ORG`, `SYSTEM`,
   `PROJECT`, `PERSON`, or one the customer names), case-sensitive or not, whole word or not. Entered
   by an owner or consultant; every change is an audit-log event with who and when, without the value
   in the event text. Stored encrypted with the workspace data key (ADR 0010), versioned append-only
   (a scan records the version it used), deleted with the workspace. Customer patterns are compiled
   with a linear-time engine (RE2), so a pattern cannot hang the worker, with a length cap.
2. **Patterns**, ported from Wordsworth's `detectors.py` (MIT, attribution in the dependencies page):
   e-mail; Dutch and international phone numbers; IBAN with mod-97; BSN with the 11-proof (nine
   digits, a shape-only match that fails the proof is left alone); postcode with house number, the
   whole span (Wordsworth measured that the recogniser removes the city and leaves postcode and house
   number, the identifying half), post-box postcodes left alone; URLs whose path carries a person
   (`/in/<name>`, `/users/<name>`, `/personal/<name>`, `/files/<user>/`, `~name`).
3. **Recogniser** for `PERSON` and `ADDRESS` (and `LOCATION` only when it is part of an address).
   A **never-mask list** applies to this layer only, on whole spans: a recogniser span whose whole text
   equals a never-mask term is dropped (role titles such as "Functionaris Gegevensbescherming",
   product names, the standard's own vocabulary). Wordsworth measured that a recogniser types common
   nouns such as "ambtenaren" as a person. A never-mask entry never removes a dictionary or pattern
   span, so "CISO" on the list does not unmask `ciso@example.nl`.

Overlaps: the span of the earlier layer wins; within a layer the longer span wins. A value already
masked by an earlier layer is not offered to a later one.

The BSN pattern needs only the 11-proof, as in Wordsworth; about one random nine-digit number in eleven
passes it, so invoice and order numbers will sometimes be masked as a BSN. That is over-masking, which
is measured; a context cue is added only if it costs audit quality.

### Which recogniser

| Option | For | Against |
|---|---|---|
| presidio-nl-v2 (EUPL-1.2) | Presidio with spaCy or transformers, one API | Older line; its slim successor below replaced it |
| OpenAnonymiser Light (EUPL-1.2) | spaCy NER plus the GLiNER PII model (contextual, multilingual); measured inside Wordsworth on real Dutch text (meting 07 to 09: person recall 1.00 on 11 names, a small set; over-detection of common nouns, fixed with lists); offsets per entity | About 3 GB image; slow on CPU; its own pattern recognisers are off (layer 2 covers that); offsets are relative to the text without leading whitespace (Wordsworth #605) |
| Wordsworth's pipeline (MIT) | Deterministic layer, lists, evaluation harness, keyed pseudonyms | Not a recogniser itself: it calls OpenAnonymiser |

Choice: **OpenAnonymiser Light as an unmodified, separately run service**, our own instance in the
product's namespace with a network policy that lets only the worker reach it and denies its egress.
Never a shared or hosted instance. Wordsworth's deterministic detectors are ported into layer 2;
Wordsworth's evaluation format (gold JSONL with offsets, leaks per layer) is reused for measurement.
The adapter strips and re-adds leading whitespace so offsets line up, and has a test for it. The
recogniser sits behind a `Detector` port; spaCy alone, or a GPU build, are other adapters measured by
the same gold set. Before the image is built: licence check of the spaCy model and the GLiNER weights
for commercial use, recorded in the dependencies page; if one fails, the adapter uses another model
and the gold set decides.

### Placeholders

`[<TYPE>-<CODE>]`, CODE ten characters of Crockford base32 (50 bits) from HMAC-SHA256(workspace
masking key, type + normalised value). Normalisation: NFKC, case folded, whitespace collapsed,
surrounding punctuation dropped. The masking key is a per-workspace secret through the KMS port.
Within one scan the worker keeps the reverse map. Two different normalised values with the same code
in one scan stop the scan with `masking_collision`; at a thousand people the chance is about four in
ten billion, at ten thousand about four in a hundred million, so there is no escalation logic. One
placeholder can stand for several surface forms ("Veenstra", "VEENSTRA"); in restored model text it
becomes the first surface form in that request. A short form such as "J. de Vries" next to "Jan de Vries" gets its own placeholder; how often
one gold person gets two placeholders is measured, not hidden. Text in a document that already looks
like a placeholder is itself masked as `PLACEHOLDER_LIKE`, so a document cannot plant one (T22).

Labels are English in the code; the set lives in configuration.

### Quotes and offsets (ADR 0005)

The masked passage is what the model saw, so the quote is verified there, with the existing
normalisation `N`. Its offsets go through two maps: normalised to masked (`N` already keeps that), and
masked to original (the mask's offset map; a placeholder maps to its whole original span). The stored
and shown quote is the original slice at those offsets. A quote that starts or ends inside a
placeholder is dropped and counted, like any other failed quote: widening it would show text the model
did not quote. The 20 to 600 character limits apply to the masked quote, the text the model produced.
A property test: for any passage and any substring of its masked text that starts and ends outside a
placeholder, the stored text is a slice of the original passage, and the passage's own offset map
sends that slice back to exactly that substring (not a fresh mask of the slice, which would lose the
recogniser's context).

### Restoring other model text

Rationales, topic summaries, contradiction explanations, actions and interview questions are restored
before they are stored, from the placeholders of the request that produced them only: a placeholder
the model copied from one requirement's passages cannot turn into a person in another requirement's
finding. A placeholder of that request that comes back with a bracket lost (`PERSON-K7Q2XD9M3A`,
`PERSON-K7Q2XD9M3A]`) is restored too when its type and code are exactly the request's, and counted
separately (`unbracketed_restored`). Any other placeholder-shaped string, or unbracketed code of a known
type, becomes "[unknown reference]" and is counted; it is never matched to the nearest code. An unbracketed
code without a digit is read as a hyphenated word (`PROJECT-MANAGEMENT`, `project-documenten`) and left as
written, in documents and in model text, unless it is exactly one of the request's own placeholders. Within a scan the stored, restored text is what later steps show;
what later roles send is built again from masked forms (above).

### What the customer sees

- **Masking page** (owner, consultant): the dictionary and never-mask list, with a test field: paste
  a sample text and see it masked, without a model call and without storing it.
- **Masking report per scan**: counts per type, per dictionary entry and per document, the layers and
  their versions, the dictionary version; refused requests; no values. Downloadable with the scan.
- **What the model saw**, per finding: the cited passages in their masked form next to the original,
  computed again on request from the stored text, the masking key, the dictionary version and the
  recogniser spans the scan used. Those spans (offsets and types, no text) are kept per scan, so the
  view does not depend on the recogniser being up or on its current version. In zero-retention mode,
  once the text is gone, the view says it cannot be shown.

### Failure

The recogniser is called per passage with a timeout and one retry. Unreachable, an error, an invalid
offset or a timeout after the retry: the scan step stops with `masking_unavailable` before any model
call of that scan, and the screen says masking could not run and nothing was sent. A residual hit:
see the guard above. Neither falls back to fewer layers.

### Cost and caching

Detection results (spans and types, no text) are cached per passage hash and detector version, so a
rescan runs the recogniser on changed passages only. Masked text is stable across scans while the
dictionary, the never-mask list and the detector versions stay the same; a change to any of them
invalidates cached model answers for the passages whose masked text changes, and the scan's estimate
shows that before it starts.

### Configuration

`MASKING` (`on` by default; `off` refused unless the data class is `synthetic`), `MASKING_NER_URL`,
`MASKING_NER_TIMEOUT_S`, the placeholder label set. The start-up check of ADR 0003 refuses data class
`customer` without masking and a recogniser URL.

## Risks / Trade-offs

- **Over-masking hurts the audit.** A masked supplier or role name can turn a covered requirement into
  an interview question. Mitigation: never-mask list, the masked-versus-unmasked evaluation, the
  report per scan.
- **Under-masking is silent by nature.** A name the recogniser misses goes out. Mitigation: the guard
  catches layers 1 and 2; layer 3 has a measured leak rate on the gold set, stated with its confidence
  interval; the customer dictionary covers names they know matter.
- **Latency.** GLiNER on CPU is slow. Measured before the decision to ship; a GPU node or a lighter
  model is an adapter, not a redesign.
- **Placeholders cost tokens.** Roughly eight to twelve tokens each instead of two or three for a
  name; measured.
- **Legal reading.** Pseudonymised data stays personal data for us. Whether it is for the provider is
  a legal question this design does not settle; the site does not claim it.

## Measurement

Specified in `specs/pseudonymisation-evaluation/spec.md`. The masker is deterministic, so running it
five times on one gold set gives one sample, not five: the leak rate is measured once, on many
independent planted identifiers (at least 300 per type, 1,000 person names; zero leaks in 300 gives a
Wilson 95 % upper bound of about 1.3 %, in 50 only about 7 %). Leaks are counted at span level in the
masked passages (a gold span with any character outside a placeholder) and, as a backstop, by
searching every captured request of five full scans for each gold value whole, which catches
re-exposure through later roles. The never-mask list is tuned on two lab companies and the framework
sets and frozen before the third company, the held-out one, is measured. Audit quality: masked and
unmasked runs made side by side on the same day and model (not against an older baseline), paired per
requirement, with a bootstrap interval on the difference in agreement. Breakdown cells with fewer than
ten requirements are shown but not concluded from.

## Open questions

- Whether the customer's own organisation name is in the dictionary by default (masked) or left alone
  (it is in every document and hardly personal). Default: left alone, the customer can add it.
- Whether a consultant may edit the dictionary or only the owner. Default: owner and consultant, as
  with own standards.
