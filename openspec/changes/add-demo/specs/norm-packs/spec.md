# norm-packs

## ADDED Requirements

### Requirement: Pack format

The system SHALL load a norm pack from a versioned file holding, per requirement: clause number, a
short label and a question in our own words, whether documented information is required, and search
terms; and SHALL refuse a pack that fails its schema. Serves: FO-012.

#### Scenario: Valid pack

- **WHEN** the demo pack is loaded
- **THEN** 15 requirements are available and the audit records pack id and version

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

### Requirement: Demo pack for ISO/IEC 27001:2022

The system SHALL ship a demo pack with these 15 requirements: clauses 5.2, 6.1.2, 6.1.3, 9.2, 9.3 and
Annex A controls 5.1, 5.15, 5.18, 5.24, 5.30, 6.3, 8.13, 8.15, 8.24, 8.28; and SHALL label it on screen
and in the export as a subset. Serves: FO-012.

#### Scenario: Completeness against the manifest

- **WHEN** the pack's clause numbers differ from the manifest list in the test
- **THEN** `verify.sh` fails

#### Scenario: Subset is stated

- **WHEN** the screen or export shows results
- **THEN** it states "15 of the standard's requirements; not a full assessment"

### Requirement: Applicability is the auditor's call

The system SHALL let the auditor mark a requirement not applicable with a justification, and SHALL
skip triage calls for it from then on. Serves: FO-014, FO-016.

#### Scenario: Marked not applicable

- **WHEN** the auditor marks control 8.28 not applicable with a note
- **THEN** its effective state is `not_applicable`, the note is shown, and the next scan makes no call for it
