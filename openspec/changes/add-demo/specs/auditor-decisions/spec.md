# auditor-decisions

## ADDED Requirements

### Requirement: Decision and note per requirement

The system SHALL let the auditor record for any requirement a state (`conform`, `minor`, `major`,
`unclear_interview`, `not_applicable`) with a note, or a note alone, stored as a new row with actor
and time; existing rows SHALL never be changed or removed. Serves: FO-016.

#### Scenario: Override

- **WHEN** the proposal is `minor` and the auditor records `conform` with a note
- **THEN** the effective state is `conform`, and the proposal, the decision, its note and its time are all shown

#### Scenario: Second thoughts

- **WHEN** the auditor records a second decision
- **THEN** both rows exist and the newest is effective

#### Scenario: Not applicable needs a reason

- **WHEN** `not_applicable` is recorded without a note
- **THEN** the response is 422

### Requirement: Effective state shows its origin

The system SHALL present for each requirement the AI proposal and the auditor decision as separate
fields, and an effective state that is the latest decision when one exists and the current proposal
otherwise. Serves: FO-016, FO-014.

#### Scenario: Undecided

- **WHEN** no decision exists
- **THEN** the effective state equals the proposal and is marked "AI proposal, not reviewed"

### Requirement: Decisions survive scans and flag change

The system SHALL keep decisions across scans and SHALL mark a decision "evidence changed since
decision" when a later scan's proposal differs in state or quoted passages from the one the decision
was made on. Serves: FO-016.

#### Scenario: Evidence changed

- **WHEN** the auditor decided on scan 1 and scan 2 proposes a different state
- **THEN** the decision stays effective and carries the marker

### Requirement: Decisions on contradictions

The system SHALL let the auditor mark a contradiction `confirmed` or `dismissed` with a note, by the
same append-only rule. Serves: FO-016, FO-010.

#### Scenario: Dismissed

- **WHEN** the auditor dismisses a contradiction with a note
- **THEN** it leaves the open list, stays retrievable with its note, and is not reopened by a later scan that finds the same pair of claims
