# norm-packs

## ADDED Requirements

### Requirement: Pack format

The system SHALL load a norm pack from a versioned file holding, per requirement: clause number, a
short label and a question in our own words, whether documented information is required, and search
terms; and SHALL refuse a pack that fails its schema. Serves: FO-012.

#### Scenario: Valid pack

- **WHEN** the demo pack is loaded
- **THEN** all requirements of the pack are available and the audit records pack id and version

#### Scenario: Invalid pack

- **WHEN** a pack lacks the documented-information flag on one requirement
- **THEN** the process refuses to start and names the requirement

### Requirement: No standard text

The system SHALL hold no literal text of a standard in a pack, prompt, screen or export; a pack has no
field for it, labels are at most 80 and questions at most 300 characters, and each pack names who
checked the wording against a licensed copy. Serves: FO-012 (no id covers licensing).

#### Scenario: Pack lint

- **WHEN** a pack contains a field outside the schema, an over-long question, or no reviewer entry
- **THEN** `verify.sh` fails

#### Scenario: What reaches the model

- **WHEN** a triage request is built
- **THEN** the only pack content in it is the clause number, our label, our question and the documented-information flag

### Requirement: Full packs for ISO/IEC 27001:2022 and ISO 9001:2015, demo scope per audit

The system SHALL ship two packs listing every requirement of the standard in our own words:
`iso27001-2022` (clauses 4 to 10, 30 entries since pack 1.1.0, and Annex A, 93 entries) and `iso9001-2015` (53
entries), each requirement with a theme, label, question and documented-information flag. An audit
SHALL take a scope per standard (a subset of the pack's clauses), and the screen and export SHALL
state the scope as "<n> of <total> requirements in scope; not a full assessment". The demo scope is
the 15 clauses 5.2, 6.1.2, 6.1.3, 9.2.2, 9.3.3, A.5.1, A.5.15, A.5.18, A.5.24, A.5.30, A.6.3, A.8.13,
A.8.15, A.8.24, A.8.28 of ISO/IEC 27001:2022 and the 12 clauses 4.3, 5.2, 6.2, 7.2, 7.5.3, 8.2.1,
8.4.1, 8.7, 9.1.2, 9.2, 9.3, 10.2 of ISO 9001:2015. Serves: FO-012.

#### Scenario: Completeness against the manifest

- **WHEN** a pack's clause numbers differ from the manifest counts in the test, or a demo-scope clause is missing or has no search terms
- **THEN** `verify.sh` fails

#### Scenario: Scope is stated

- **WHEN** the screen or export shows results
- **THEN** it states per standard "15 of 120 requirements in scope; not a full assessment" and "12 of 53 requirements in scope; not a full assessment"

### Requirement: Our own words, checked by code

The system SHALL refuse a pack whose question is not phrased as a question, or whose label, question
or theme uses the normative verb "shall", and SHALL build model requests from a pack requirement only
through one function that returns the clause number, label, question and documented-information flag.
Serves: FO-012 (no id covers licensing).

#### Scenario: Normative sentence

- **WHEN** a pack question reads "The organisation shall …"
- **THEN** the pack is refused and `verify.sh` fails

#### Scenario: Model payload

- **WHEN** the model payload of a requirement is built
- **THEN** it holds exactly the clause, label, question and documented-information flag

### Requirement: Applicability is the auditor's call

The system SHALL let the auditor mark a requirement not applicable with a justification, and SHALL
skip triage calls for it from then on. Serves: FO-014, FO-016.

#### Scenario: Marked not applicable

- **WHEN** the auditor marks control 8.28 not applicable with a note
- **THEN** its effective state is `not_applicable`, the note is shown, and the next scan makes no call for it
