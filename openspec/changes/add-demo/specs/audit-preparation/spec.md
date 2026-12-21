# audit-preparation

## ADDED Requirements

### Requirement: Action list from open items

The system SHALL keep one action for each requirement whose effective state is `minor`, `major`,
`unclear_interview` or `not_assessed`, for each open or confirmed contradiction, and for each
unreadable document. Each action has a type set by code (`change_document`, `find_evidence`,
`interview`, `resolve_contradiction`, `read_by_hand`), a proposed text, a priority with its reason, and
a link to its source. Serves: FO-017.

#### Scenario: Contradiction

- **WHEN** a contradiction is open
- **THEN** one action of type `resolve_contradiction` links to it and names both documents

#### Scenario: Unreadable document

- **WHEN** a scanned PDF has no text layer
- **THEN** one action of type `read_by_hand` names the file

#### Scenario: Auditor overrules

- **WHEN** the auditor records `conform` for a requirement that had an action
- **THEN** the action is closed with the reason "decided by auditor" and stays retrievable

#### Scenario: Auditor opens a gap

- **WHEN** the auditor records `minor` for a requirement that was proposed `conform`
- **THEN** an action exists at once, with a standard text for its type, until the next scan proposes one

### Requirement: The auditor owns the action

The system SHALL let the auditor change an action's text, priority, responsible role, due date and
status (`open`, `done`, `dropped`), stored append-only with actor and time, and a later scan SHALL NOT
overwrite what the auditor set. Serves: FO-017, FO-016.

#### Scenario: Later scan

- **WHEN** the auditor changed the priority of an action and a new scan runs
- **THEN** the auditor's priority stays, and the proposal is shown beside it

### Requirement: Interview questions per role

The system SHALL propose one to three open questions for each action of type `interview` or
`find_evidence`, each assigned to one role from a configured list, and SHALL present them grouped by
role with the clause and quote they come from. Serves: FO-018.

#### Scenario: Nothing written about a control

- **WHEN** a requirement is `unclear_interview` because no document addresses it
- **THEN** there is at least one question for a named role, asking how it is done and what shows it

#### Scenario: Unknown role

- **WHEN** the model names a role outside the list
- **THEN** the question is kept under "role to be decided"

#### Scenario: Preparation fails

- **WHEN** the preparation call for an item fails after its retry
- **THEN** the action exists with the standard text for its type, no question is invented, and the scan ends `partial`

### Requirement: Proposed texts stay proposals

The system SHALL mark proposed action texts and questions as AI proposals until the auditor edits or
accepts them, and SHALL send no standard text to the model for them. Serves: FO-014, FO-017.

#### Scenario: Marker

- **WHEN** an action or question has not been touched by the auditor
- **THEN** it is shown as "AI proposal, not reviewed"

### Requirement: Readiness at a glance

The system SHALL show how many requirements are decided, how many are still an AI proposal, and how
many actions are open per priority, and SHALL NOT express readiness as a score, percentage of
conformity or prediction of the audit result. Serves: FO-017, FO-030.

#### Scenario: After some decisions

- **WHEN** four of fifteen requirements have a decision
- **THEN** the screen says "4 of 15 decided" with the open actions per priority
