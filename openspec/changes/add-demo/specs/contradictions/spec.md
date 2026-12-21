# contradictions

## ADDED Requirements

### Requirement: Claims with verified quotes

The system SHALL extract from each primary document statements of what the organisation says it does,
each with a topic, a one-sentence label and a quote, and SHALL keep only claims whose quote passes
quote verification. Serves: FO-010, FO-009 (partly), FO-015.

#### Scenario: Claim with a fabricated quote

- **WHEN** the model returns a claim whose quote is not in the cited passage
- **THEN** the claim is discarded and counted in the scan record

#### Scenario: Unchanged document

- **WHEN** a document's text hash and the prompt version are unchanged since the last scan
- **THEN** its claims are reused and no call is made

### Requirement: Contradictions between documents

The system SHALL report a contradiction only as a pair of claims from two different documents, each
shown with its verified quote, document name and anchor, with a one-sentence explanation.
Serves: FO-010, FO-015.

#### Scenario: Yearly versus two-yearly

- **WHEN** one document says access rights are reviewed every year and another says every two years
- **THEN** one contradiction is shown with both quotes side by side

#### Scenario: Model names a claim it was not given

- **WHEN** a comparison response refers to a claim id that was not in the request
- **THEN** that pair is dropped and counted

#### Scenario: Same document

- **WHEN** a response pairs two claims from one document
- **THEN** the pair is dropped

### Requirement: Version differences are not contradictions

The system SHALL not report a contradiction between members of one duplicate group; their differences
appear as version differences. Serves: FO-010, FO-007.

#### Scenario: Old and new policy

- **WHEN** version 3.0 says eight characters and version 3.1 says twelve
- **THEN** no contradiction is reported, and the duplicate group lists the difference

### Requirement: Contradictions link to requirements

The system SHALL show, for each requirement, the open contradictions whose quoted passages were among
that requirement's candidate passages. Serves: FO-010, FO-030.

#### Scenario: Requirement with a contradiction

- **WHEN** a requirement's candidates include a passage quoted in an open contradiction
- **THEN** the requirement shows a marker linking to it

### Requirement: Failed comparison is visible

The system SHALL mark a topic whose comparison call failed as not compared, and SHALL not present the
contradiction list as complete in that case. Serves: FO-010.

#### Scenario: Comparison fails twice

- **WHEN** the comparison call for a topic fails after one retry
- **THEN** the scan ends `partial` and the contradiction list states which topics were not compared
