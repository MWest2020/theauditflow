# audit-overview

## ADDED Requirements

### Requirement: One screen, three questions

The system SHALL offer one screen with three sections: what is connected (sources, check result, seen,
read and skipped with reasons, duplicate groups), where the gaps and contradictions are (open
contradictions, requirements by effective state), and what to do next (requirements and contradictions
awaiting a decision, ordered by state). Serves: FO-030, NFO-019.

#### Scenario: After a scan of the synthetic set

- **WHEN** the screen is opened
- **THEN** it shows two sources with counts, the open contradictions with both quotes, 15 requirements grouped by state, and the list of undecided items

#### Scenario: Before any scan

- **WHEN** no scan has run
- **THEN** the screen shows the configured sources with their check result and one button to start a scan

### Requirement: Three clicks to each core action

The system SHALL make each of these reachable from the screen in at most three clicks: start a scan,
see a requirement's quote with document and anchor, record a decision, see a contradiction's two
quotes, download the export. Serves: NFO-019.

#### Scenario: Click-count test

- **WHEN** the browser test performs each of the five actions from the loaded screen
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
- **THEN** all three sections and the decision form are usable without horizontal scrolling

### Requirement: The demo says it is a demo

The system SHALL show on every page that the instance holds synthetic data only and must not be given
customer documents. Serves: NFO-006, NFO-007.

#### Scenario: Banner

- **WHEN** any page is opened
- **THEN** the banner is visible
