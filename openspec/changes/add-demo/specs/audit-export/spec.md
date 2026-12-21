# audit-export

## ADDED Requirements

### Requirement: Complete xlsx export

The system SHALL export one xlsx with seven sheets: Landscape (topic, statement, quote, document,
anchor, and the silent topics), Actions (priority, reason, type, text, role, due date, status, source,
whether reviewed), Interview (role, question, clause, source), Requirements (every requirement of the pack with
clause, question, AI proposal, auditor decision, effective state, priority, rationale, quote, document, anchor,
note, decided at), Contradictions (both quotes, documents, anchors, status, note), Documents (source,
path, name, modified, author, size, status, skip reason, duplicate group, primary), and Scan (time,
pack id and version, counts per source and reason, model ids, token totals, scan state).
Serves: FO-020, FO-015, FO-009, FO-017, FO-018.

#### Scenario: Every requirement is present

- **WHEN** the export is produced for the demo pack
- **THEN** the Requirements sheet has 15 rows, including those `not_assessed` and `not_applicable`

#### Scenario: Proposal and decision stay apart

- **WHEN** a requirement was overridden
- **THEN** the row shows the AI proposal and the auditor decision in separate columns

#### Scenario: Partial scan

- **WHEN** the latest scan ended `partial`
- **THEN** the Scan sheet says so in its first rows and names what was not assessed

### Requirement: Cells cannot become formulas

The system SHALL write every value that comes from a document, a file name or a note as text, so that
a value starting with `=`, `+`, `-`, `@`, tab or carriage return is not evaluated. Serves: FO-020
(no NFO covers export injection).

#### Scenario: Planted formula

- **WHEN** a quoted passage or file name starts with `=HYPERLINK(`
- **THEN** the cell type is string and opening the file evaluates nothing

### Requirement: Export says what it is

The system SHALL state on the Scan sheet that results come from a document review of synthetic data,
that AI proposals are not conclusions, and which retention applies. Serves: FO-020, NFO-004.

#### Scenario: Statement present

- **WHEN** the export is opened
- **THEN** the Scan sheet carries those three statements
