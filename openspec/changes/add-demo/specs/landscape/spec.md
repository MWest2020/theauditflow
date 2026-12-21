# landscape

## ADDED Requirements

### Requirement: Documents grouped by topic

The system SHALL group the primary documents by topic, using the topics of their verified claims, so
that a document appears under every topic it makes a statement about, and SHALL list documents without
any claim separately. Serves: FO-008.

#### Scenario: Document under two topics

- **WHEN** a policy has verified claims about access review and about backup retention
- **THEN** it appears under both topics

#### Scenario: Document without claims

- **WHEN** a readable document yields no verified claim
- **THEN** it is listed under "no topic found", not left out

### Requirement: What the organisation says it does

The system SHALL show per topic a summary of one to five statements of what the documents say, each
statement referring to at least one verified claim of that topic, with the claim's quote, document and
anchor one click away. Serves: FO-009, FO-015.

#### Scenario: Statement without a source

- **WHEN** the model returns a statement that names no claim, or a claim that was not in the request
- **THEN** the statement is dropped and counted

#### Scenario: Summary fails

- **WHEN** the summary call for a topic fails after its retry, or no statement survives
- **THEN** the topic shows its claims with quotes and "no summary", and the scan ends `partial`

#### Scenario: Unchanged topic

- **WHEN** the claims of a topic and the prompt version are unchanged since the last scan
- **THEN** the summary is reused and no call is made

### Requirement: Disagreement is visible in the landscape

The system SHALL mark a topic that has an open contradiction and link to it. Serves: FO-009, FO-010.

#### Scenario: Two retention periods

- **WHEN** the topic backup retention has an open contradiction
- **THEN** the topic carries the marker and the summary is shown together with both quotes

### Requirement: Silence is visible in the landscape

The system SHALL list the configured topics about which no document makes a statement, and SHALL state
how many documents could not be read, without calling that a shortcoming. Serves: FO-009.

#### Scenario: Topic without documents

- **WHEN** no document has a claim about cryptography
- **THEN** cryptography is listed as "nothing found in N documents", with the number of unreadable documents
