# scan-chapters

## ADDED Requirements

### Requirement: Findings per chapter during the scan

The system SHALL store and serve the findings of a chapter as soon as every requirement of that chapter
in scope is triaged, while the rest of the scan runs, and SHALL NOT serve a chapter in part. Serves
FO-014, NFO-009.

#### Scenario: First chapter ready

- **WHEN** every requirement of one chapter is triaged and others are not
- **THEN** the scan's chapters show that chapter with its findings and verified quotes, and the others as not ready

#### Scenario: The job is retried

- **WHEN** the analysis job fails after a chapter was stored and runs again
- **THEN** the chapters start again and the scan ends with each requirement assessed once

### Requirement: Provisional until the scan ends

The system SHALL mark findings of a scan that has not ended `succeeded` or `partial` as provisional, and
SHALL NOT use them in readiness, totals, the report or the export. Serves FO-014.

#### Scenario: Figures during a scan

- **WHEN** a chapter is ready and the scan still runs
- **THEN** the overview returns the same figures as before the scan, and the screen says from which scan they are
