# audit-overview

## ADDED Requirements

### Requirement: One screen, three parts

The system SHALL offer one screen with three parts: landscape (sources with check result, seen, read and
skipped with reasons, duplicate groups, topics with their statements, silent topics), triage (open
contradictions and requirements by effective state and priority), and preparation (readiness, the action
list with the highest priority first, interview questions per role, items awaiting a decision).
Serves: FO-030, FO-009, FO-017, FO-018, NFO-019.

#### Scenario: After a scan of the synthetic set

- **WHEN** the screen is opened
- **THEN** it shows two sources with counts, the topics with their statements, the open contradictions with both quotes, 15 requirements with state and priority, the action list, the questions per role, and the undecided items

#### Scenario: Before any scan

- **WHEN** no scan has run
- **THEN** the screen shows the configured sources with their check result and one button to start a scan

### Requirement: Three clicks to each core action

The system SHALL make each of these reachable from the screen in at most three clicks: start a scan,
see a topic's statement with its quote, see a requirement's quote with document and anchor, record a decision, see a contradiction's two
quotes, change an action, see the questions for one role, download the export. Serves: NFO-019.

#### Scenario: Click-count test

- **WHEN** the browser test performs each of the eight actions from the loaded screen
- **THEN** none takes more than three clicks

### Requirement: The screen holds no logic

The system SHALL compute every number, state and ordering in the API; the screen SHALL only render
responses and send requests through the client generated from the OpenAPI document.
Serves: NFO-018, FO-027.

#### Scenario: Call outside the client

- **WHEN** the web source contains a network call that bypasses the generated client
- **THEN** `verify.sh` fails

#### Scenario: Same numbers by script

- **WHEN** a script calls `GET /v1/overview` with the bearer token
- **THEN** it gets the same numbers the screen shows

### Requirement: Usable on a tablet

The system SHALL render the screen without horizontal scrolling at widths from 768 pixels.
Serves: NFO-015.

#### Scenario: Tablet width

- **WHEN** the screen is rendered 768 pixels wide
- **THEN** all three parts and the decision form are usable without horizontal scrolling

### Requirement: The demo says it is a demo

The system SHALL show on every page that the instance holds synthetic data only and must not be given
customer documents. Serves: NFO-006, NFO-007.

#### Scenario: Banner

- **WHEN** any page is opened
- **THEN** the banner is visible

### Requirement: Sample data before the first scan

The system SHALL be able to show the screen on fixed example answers over the synthetic set before
the scan pipeline exists, SHALL mark the payload and every page as sample data, SHALL verify every
sample quote with the same code as real quotes, and SHALL compute priorities, action types, counts
and order with the same code as for a scan. Serves: FO-030, NFO-006, NFO-007.

#### Scenario: Sample payload

- **WHEN** `GET /v1/overview` is called with `DATA_MODE=sample`
- **THEN** the payload says `data_origin: sample`, the banner says sample data, and no model call was made

#### Scenario: Sample quote not in its document

- **WHEN** a quote in the sample answers is not found literally in its document text
- **THEN** the API refuses to start
