# audit-dashboard

## ADDED Requirements

### Requirement: Dashboard shows where the audit stands

The system SHALL compute in the API, per audit, a readiness score with its formula in words and its
parts, coverage per standard in scope, open gaps by severity, open contradictions, interview
questions, documents read and unreadable, and items awaiting a decision; and SHALL send each as a
tile with a tone and a target view. Serves: FO-030, FO-017, NFO-018.

#### Scenario: Sample audit

- **WHEN** `GET /v1/overview` is called on the sample data
- **THEN** readiness is 37 (10 of 27 requirements ready), the verdict says major gaps are open, the parts add up to 27, and the first tile is readiness

#### Scenario: Every tile leads somewhere

- **WHEN** the dashboard is rendered
- **THEN** every tile is one link to its target view, and the major-gaps tile opens the triage list filtered on `state=major`

### Requirement: Ranked blockers

The system SHALL list at most five open actions of high or medium priority as blockers, ranked by the
same order as the action list, each with its reason and a target record. Serves: FO-017.

#### Scenario: Highest first

- **WHEN** the sample dashboard is read
- **THEN** the first blocker has priority high and its target is a requirement, contradiction or document

### Requirement: Drill-down to the evidence

The system SHALL let a reader go from a requirement to its quotes, from a quote to its document with
source, path, anchor and text hash, and from a document to every requirement, contradiction and topic
that quotes it. Serves: FO-015, FO-009.

#### Scenario: Document used by both standards

- **WHEN** the management review minutes are opened
- **THEN** the record lists the quotes taken from them and that ISO 9001 clause 9.3 and the management review topic use them

#### Scenario: Same clause in two standards

- **WHEN** ISO/IEC 27001 clause 9.2.2 is opened
- **THEN** it links to ISO 9001 clause 9.2, its parent in the shared structure

### Requirement: Decisions from the screen

The system SHALL accept decisions on requirements and contradictions and changes to actions through
the API, store them append-only with actor and time, make the newest effective, and refuse a write
from a browser page of another origin. Serves: FO-016, FO-027.

#### Scenario: Override and undo

- **WHEN** the auditor sets A.5.18 to conform with a note and then returns it to the proposal
- **THEN** both rows exist, the effective state is the proposal again, and the readiness counts follow

#### Scenario: Dismiss needs a reason

- **WHEN** a contradiction is dismissed without a note
- **THEN** the response is 422

#### Scenario: Foreign origin

- **WHEN** a write arrives with an `Origin` header other than the configured base URL
- **THEN** the response is 403 and nothing is stored

### Requirement: Detail and summary views

The system SHALL offer a detail view (the auditor's and consultant's emphasis) and a summary view
(the director's emphasis) of the same data, chosen in the route, that differ only in order and
wording. The switch is labelled `Detail | Summary`, not with role names, so it is not confused with
the Auditor role. Serves: FO-030, NFO-019.

#### Scenario: Same numbers

- **WHEN** both views of the dashboard are rendered
- **THEN** every number shown in one is the same number in the other

### Requirement: Printable report

The system SHALL offer a report view per standard that prints on A4 without navigation, with the
sample-data notice and the scope note on every page. Serves: FO-020, FO-021 (screen form only).

#### Scenario: Print

- **WHEN** the report is rendered with print media
- **THEN** navigation is hidden and the notice and scope note are visible
