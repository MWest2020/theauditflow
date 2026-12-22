# audit-plan

## ADDED Requirements

### Requirement: Planned audit per workspace

The system SHALL keep per workspace the planned audit date, the auditor, the firm and a scope note,
changeable by owner and consultant and readable by every member, and SHALL log each change.

#### Scenario: Auditor tries to change the plan

- **WHEN** an auditor saves a plan
- **THEN** the API answers 403 and an event with outcome `denied` is recorded

#### Scenario: Consultant plans the audit

- **WHEN** a consultant saves a date, auditor and scope
- **THEN** every member sees them on the overview and an `audit.plan` event exists
