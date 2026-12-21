# source-coverage

## ADDED Requirements

### Requirement: Include and exclude folders

The system SHALL let an admin set, per source, which folders are included and which paths or patterns
are excluded, with exclusion taking precedence, and SHALL not fetch anything that is excluded.
Serves: FO-005.

#### Scenario: Excluded folder

- **WHEN** `Archive/` is excluded and a scan runs
- **THEN** no request is made for any file under `Archive/`, and the coverage report shows the folder as excluded by rule

#### Scenario: Exclusion wins

- **WHEN** a path matches an include and an exclude rule
- **THEN** it is excluded

#### Scenario: Preview

- **WHEN** an admin opens the browse view
- **THEN** each folder shows whether the current rules include or exclude it

### Requirement: Coverage report per scan

The system SHALL record for every entry a source listed whether it was read or skipped and why, SHALL
derive the counts from those records, and SHALL offer the list through the API and in the export.
Serves: FO-006, FO-030, FO-005.

#### Scenario: Why was this file not read

- **WHEN** an auditor filters the coverage list on reason `no_text_layer`
- **THEN** the files without a text layer are listed with path and size

#### Scenario: Counts add up

- **WHEN** a scan has finished
- **THEN** for every source, seen equals read plus skipped, and the per-reason counts sum to skipped

#### Scenario: Old scans

- **WHEN** a scan is older than the configured number of kept scans
- **THEN** its per-file rows are removed and its counts remain

### Requirement: Backoff and retry budget

The system SHALL retry source requests that fail with 429, 502, 503, 504 or a connection error, using
the server's `Retry-After` when given and otherwise exponential delay with jitter up to a cap, at
most six attempts per request, within a concurrency limit and a retry budget per source and scan.
Serves: NFO-010.

#### Scenario: Retry-After honoured

- **WHEN** a source answers 429 with `Retry-After: 20`
- **THEN** the next attempt for that source starts no sooner than 20 seconds later

#### Scenario: Budget spent

- **WHEN** a source keeps answering 503 until the retry budget is spent
- **THEN** that source stops with `rate_limited`, the other sources continue, and the scan ends `partial`

#### Scenario: Authorisation errors are final

- **WHEN** a source answers 401 or 403
- **THEN** no retry is made

### Requirement: A source with nothing read is a warning

The system SHALL mark a source that was reachable and yielded zero read documents as needing
attention. Serves: FO-030.

#### Scenario: Wrong folder chosen

- **WHEN** the included folder holds only subfolders that are all excluded
- **THEN** the source shows "0 documents read" as a warning with the rule that caused it
