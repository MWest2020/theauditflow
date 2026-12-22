# at-a-glance

## ADDED Requirements

### Requirement: Verdict per standard from a rule in code

The system SHALL give each standard in the audit one verdict, in control, not yet or unknown, from a
versioned rule in code: in control only when no major gap is open, every must-have requirement is
covered, no open contradiction touches the standard, nothing is unclear or not assessed, every
requirement has a person's decision and no decision is disputed by the auditor; unknown without an
assessment or with more than 20% not assessed; not yet otherwise. The organisation's verdict SHALL be
the worst of its standards.

#### Scenario: One failing condition

- **WHEN** every condition holds except one open major gap
- **THEN** the standard's verdict is not yet and the major-gap condition links to the major gaps

#### Scenario: Nothing assessed

- **WHEN** no scan has produced results
- **THEN** the verdict is unknown

### Requirement: Readiness, not certification

The system SHALL state with the verdict that it is audit readiness from the documents and decisions
recorded, not a certificate and not a statement of compliance.

#### Scenario: Overview shown

- **WHEN** a member opens the overview
- **THEN** the statement is shown next to the verdict
