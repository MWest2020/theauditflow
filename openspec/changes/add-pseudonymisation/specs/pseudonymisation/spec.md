# pseudonymisation

## ADDED Requirements

### Requirement: No model request carries an unmasked identifier the deterministic layers find

With masking on for the workspace, the system SHALL mask passages, their labels, document names and
own-standard text before any role builds a model request; SHALL build every request, including those of roles that read earlier results (claims,
quotes), from masked forms only; and the provider port SHALL refuse any request to a real or fake
provider in which the workspace dictionary or the validated patterns still find a value outside an
issued placeholder in a document-derived slot. The refusal SHALL NOT be caught by any fallback.
Serves NFO-007, NFO-006.

#### Scenario: A passage with an e-mail address and a valid BSN

- **WHEN** a scan sends a passage holding `j.devries@example.nl` and a BSN that passes the 11-proof
- **THEN** the captured request holds `[EMAIL-…]` and `[BSN-…]` placeholders and neither value

#### Scenario: A document name with a person's name in the dictionary

- **WHEN** a document is named after a dictionary entry and a role sends that name
- **THEN** the captured request holds the placeholder in the document attribute, not the name

#### Scenario: A value slips past the mask

- **WHEN** a test bypasses the mask and a request still holds a dictionary term
- **THEN** the port refuses the request, the item becomes `not_assessed` with reason `masking_refused`, and the scan record counts it

#### Scenario: Refused during selection

- **WHEN** a select request is refused by the guard
- **THEN** the selection part is not replaced by its first candidates and the requirement becomes `not_assessed` with reason `masking_refused`

#### Scenario: A later role reads a quote with a recognised name

- **WHEN** a claim quote holds a name that only the recogniser found and the summarize role reads that claim
- **THEN** the summarize request carries the name's placeholder, not the name

### Requirement: Placeholders are stable per workspace without a stored list of people

The system SHALL derive each placeholder from a keyed hash of the type and the normalised value with a
per-workspace key held through the KMS port, SHALL give the same value the same placeholder in every
passage and every scan of that workspace and a different one in another workspace, and SHALL NOT store
a table from values to placeholders. Serves NFO-007, NFO-003.

#### Scenario: The same person in two documents and two scans

- **WHEN** "Anouk Verbeek" appears in two documents and the workspace is scanned twice
- **THEN** every request in both scans carries the same `[PERSON-…]` placeholder for her

#### Scenario: Another workspace

- **WHEN** the same name appears in a document of another workspace
- **THEN** its placeholder differs

#### Scenario: An unchanged rescan

- **WHEN** a workspace is scanned again with no document, dictionary or detector change
- **THEN** every model answer comes from the cache and no model call is made

#### Scenario: Two values with one code

- **WHEN** a test key makes two different values in one scan produce the same code
- **THEN** the scan stops with `masking_collision` before any model call

### Requirement: Quotes are verified against what the model saw and stored as the original text

The system SHALL verify a quote against the masked passage the model received, with the normalisation
and length limits of ADR 0005 applied to the masked quote, SHALL store and show the slice of the
original passage at the mapped offsets, and SHALL drop and count a quote that starts or ends inside a
placeholder. Serves FO-015.

#### Scenario: A quote with a placeholder

- **WHEN** the model quotes "approved by [PERSON-K7Q2XD9M3A] on 3 March" from a masked passage
- **THEN** the stored quote is the original "approved by Anouk Verbeek on 3 March", a slice of the passage

#### Scenario: A quote that is not in the masked passage

- **WHEN** the model returns a quote that the masked passage does not contain
- **THEN** it is dropped and counted, as without masking

#### Scenario: A quote that cuts a placeholder

- **WHEN** the model's quote ends with `[PERSON-K7Q2` inside a placeholder
- **THEN** it is dropped and counted, not widened

### Requirement: Model text is restored before it is stored

The system SHALL replace, in rationales, summaries, contradiction explanations, actions and interview
questions, every placeholder that was in the request producing that text by its original value before
storing it, and SHALL replace any other placeholder-shaped string by "[unknown reference]" and count
it. A placeholder of that request that the model returns with one or both brackets lost SHALL be
restored too, and counted separately, only when its type and code are exactly those of a placeholder
the request carried; any other unbracketed code of a known type SHALL become "[unknown reference]" and be
counted, except an unbracketed code without a digit, which SHALL be left as written: a type word, a hyphen
and a ten-letter word (`PROJECT-MANAGEMENT`) is an ordinary hyphenated word. Serves FO-009, FO-015.

#### Scenario: An interview question naming a person

- **WHEN** the prepare role writes "Ask [PERSON-K7Q2XD9M3A] how the review was recorded"
- **THEN** the stored question names Anouk Verbeek

#### Scenario: A placeholder the mask never issued

- **WHEN** the model writes `[PERSON-ZZZZZZZZZZ]`, which no passage of the scan carried
- **THEN** the stored text says "[unknown reference]" and the scan record counts one

#### Scenario: A placeholder of the request with its brackets lost

- **WHEN** the request carried `[PERSON-K7Q2XD9M3A]` and the model writes "PERSON-K7Q2XD9M3A's taak"
- **THEN** the stored text says "Anouk Verbeek's taak" and the scan record counts one restoration without brackets

#### Scenario: An unbracketed code the request did not carry

- **WHEN** the model writes `PERSON-K7Q2XD9M3A` in an answer to a request that did not carry that placeholder
- **THEN** the stored text says "[unknown reference]" there and the scan record counts one

#### Scenario: A hyphenated word in capitals

- **WHEN** the model writes "PROJECT-MANAGEMENT" and the request carried no such placeholder
- **THEN** the stored text says "PROJECT-MANAGEMENT" and nothing is counted

#### Scenario: A placeholder from another request

- **WHEN** a triage answer for one requirement names a placeholder that was only in another requirement's request
- **THEN** the stored text says "[unknown reference]" there

### Requirement: A document cannot plant a placeholder

The system SHALL mask text in a document that has the shape of a placeholder as its own type before any
other layer runs. Serves no id (threat model T22).

#### Scenario: A planted placeholder

- **WHEN** a document contains the literal text `[PERSON-K7Q2XD9M3A]`
- **THEN** the request carries a `[PLACEHOLDER_LIKE-…]` placeholder there, and restoration gives back the document's own text

#### Scenario: An ordinary hyphenated word

- **WHEN** a document contains "project-management" or "project-documenten"
- **THEN** the request carries the word as written: an unbracketed code counts as planted only when its ten
  characters hold a digit

### Requirement: Masking that cannot run stops the scan before any model call

The system SHALL stop a scan before its first model call with status `masking_unavailable` when the
recogniser is unreachable, errs, times out after one retry or returns offsets outside the passage, and
SHALL NOT fall back to fewer layers. Serves NFO-007.

#### Scenario: Recogniser down

- **WHEN** a scan starts and the recogniser does not answer
- **THEN** no model call is recorded for that scan and the scan shows `masking_unavailable`

### Requirement: Masking is the owner's choice per workspace, and fails closed when on

The system SHALL keep masking off for a workspace until its owner switches it on (no existing workspace
changes unasked), SHALL let only the owner switch it, recorded in the audit log, SHALL refuse to switch it
on when the instance has no masking key or no recogniser, and SHALL, while it is on, mask and guard every
request as above. The process SHALL refuse to start with data class `customer` when the instance cannot
mask (no `MASKING_SECRET` or no `MASKING_NER_URL`). Serves NFO-007, NFO-006.

#### Scenario: Off by default

- **WHEN** a workspace has never had masking switched on and a scan runs
- **THEN** the requests carry the text as written and the scan record holds no masking report

#### Scenario: A consultant tries to switch it

- **WHEN** a consultant asks to switch masking on
- **THEN** the request is refused with 403 and the setting stays as it was

#### Scenario: An instance that cannot mask

- **WHEN** the owner switches masking on and no recogniser is configured
- **THEN** the request is refused with `masking_unavailable` and the setting stays off

#### Scenario: Customer data on an instance without masking

- **WHEN** the configuration says data class `customer` and no `MASKING_NER_URL`
- **THEN** start-up fails with a message that names the setting

### Requirement: The customer steers the mask and sees what it did

The system SHALL let an owner or consultant keep a workspace dictionary (literal terms and patterns
with a type, patterns compiled by a linear-time engine) and a never-mask list for the recogniser layer,
stored encrypted, versioned and recorded in the audit log without the value; SHALL give a masking
report per scan with counts per type, per dictionary entry and per document and no values; and SHALL
show per finding the cited passages as the model saw them, computed on request from the stored text,
the dictionary version and the recogniser spans kept for the scan. Serves NFO-005, NFO-007, FO-015.

#### Scenario: A dictionary term

- **WHEN** an owner adds the project code "ORCA-7" and the next scan reads a passage with it
- **THEN** the request carries a placeholder, the report counts one hit for that entry, and the audit log records the change without the term

#### Scenario: A never-mask term

- **WHEN** "Functionaris Gegevensbescherming" is on the never-mask list and the recogniser types it as a person
- **THEN** it is sent as written

#### Scenario: A never-mask term does not unmask a pattern

- **WHEN** "CISO" is on the never-mask list and a passage holds `ciso@example.nl`
- **THEN** the e-mail address is still masked

#### Scenario: The report holds no values

- **WHEN** the masking report of a scan with masked names is fetched
- **THEN** it contains counts and labels and none of the masked values

#### Scenario: What the model saw, a viewer

- **WHEN** a viewer opens a finding's "what the model saw" view while the recogniser is down
- **THEN** the cited passages are shown masked next to the original from the spans kept for the scan, and nothing new is stored
