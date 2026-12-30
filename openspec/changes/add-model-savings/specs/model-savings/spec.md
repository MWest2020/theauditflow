# model-savings

## ADDED Requirements

### Requirement: Repeated prompt parts are read from the provider's cache

The system SHALL mark the part of a model request that other requests of the same scan start with, so that a
provider with prompt caching can read it from its cache, and SHALL NOT mark a part that differs per request.
The text sent SHALL be the same with and without marks. Serves FO-023.

#### Scenario: Selection over the same documents

- **WHEN** a scan selects passages for several requirements and no candidate was cut
- **THEN** every selection request starts with the same marked documents and ends with its own requirement

#### Scenario: Candidates cut per requirement

- **WHEN** a scan has more passages than `TRIAGE_MAX_PASSAGES`
- **THEN** the documents in a selection request are not marked

### Requirement: Evaluation runs may use batches, live scans never do

The system SHALL make an evaluation's model calls in batches when the provider offers them, SHALL leave the
jobs of such a run to the evaluation's own process, and SHALL make a live scan's calls directly. Serves FO-023.

#### Scenario: The deployment's worker during a batch evaluation

- **WHEN** a batch evaluation has a job ready
- **THEN** the deployment's worker does not claim it while the evaluation runs

#### Scenario: The evaluation is gone

- **WHEN** no process has worked on a batch job for 15 minutes
- **THEN** any worker may claim it and finish the scan with direct calls

### Requirement: Cached and batched calls are priced as billed

The system SHALL record per call how many input tokens were read from and written to the provider's cache and
whether it ran in a batch, SHALL price each part at its own listed price, and SHALL count calls that wait
for a batch against the token budget and the monthly cap. Serves FO-023.

#### Scenario: A call with a cache read

- **WHEN** a billed call returns with cached input tokens
- **THEN** those tokens cost the listed cache price, the rest the input price, and the scan's and the month's totals grow by the sum

#### Scenario: A batch near the cap

- **WHEN** the calls waiting for a batch would bring the month's spend to the cap
- **THEN** no further call is made and the scan ends partial with reason `monthly_budget`
