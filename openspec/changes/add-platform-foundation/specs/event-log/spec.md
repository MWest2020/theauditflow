# event-log

## ADDED Requirements

### Requirement: Record who did what and when

The system SHALL append one event for each sign-in, workspace, membership, token, secret, source,
scan, decision and export action, holding time, actor, action, object id, request id and outcome.
Serves: NFO-005.

#### Scenario: Scan start is recorded

- **WHEN** a consultant starts a scan
- **THEN** an event exists with that user as actor, action `scan.start` and the scan id as object

#### Scenario: Refused action is recorded

- **WHEN** a viewer attempts a state change and gets 403
- **THEN** an event with outcome `denied` exists

### Requirement: Events cannot be changed

The system SHALL refuse update and delete on events for the application role; only the retention job
removes events, only those past retention, and the database itself SHALL refuse to delete an event
younger than 365 days. Serves: NFO-005.

#### Scenario: Update attempt

- **WHEN** the application role issues `UPDATE` or `DELETE` on the event table
- **THEN** the database rejects it

### Requirement: Events hold no content

The system SHALL store identifiers and fixed codes in events and never document text, quotes, file
names, notes, secret values or token values. Serves: NFO-005, NFO-003, NFO-004.

#### Scenario: Scan after the full test run

- **WHEN** the test suite has run and the event table is searched for every secret, token value and quote the tests created
- **THEN** no match is found

### Requirement: Retention of at least twelve months

The system SHALL keep events for a configured period of at least 365 days (default 400) and SHALL
refuse to start with a shorter value. Events of a deleted workspace stay until that period ends.
Serves: NFO-005.

#### Scenario: Too-short retention

- **WHEN** the configured retention is below 365 days
- **THEN** the process exits at start with a configuration error

#### Scenario: Retention job

- **WHEN** the retention job runs
- **THEN** it removes only events older than the configured period

### Requirement: Owners and auditors can read the log

The system SHALL let a workspace's owners and auditors list events of that workspace, filtered by
time, actor and action, in pages. Serves: NFO-005, FO-027.

#### Scenario: Filtered list

- **WHEN** an owner or auditor lists events for action `export.download` in a date range
- **THEN** the response holds only matching events of that workspace, newest first, with a cursor for the next page

#### Scenario: Consultant asks for the log

- **WHEN** a consultant or viewer calls the endpoint
- **THEN** the response is 403
