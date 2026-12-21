# document-intake-hardening

## ADDED Requirements

### Requirement: Extraction runs in a limited child process

The system SHALL extract each file in a child process with limits on memory, CPU time, wall time and
open files and without credentials in its environment, and SHALL turn a crash or limit hit into a
skip reason. Serves: FO-004 (no NFO covers hostile files).

#### Scenario: Parser exhausts memory

- **WHEN** a crafted file makes the parser allocate beyond the limit
- **THEN** the child is killed, the file is skipped with `parse_error`, and the worker continues

#### Scenario: No credentials in the child

- **WHEN** the child process environment is inspected in a test
- **THEN** it contains no database, key service, provider or source credential

#### Scenario: Macro-enabled file

- **WHEN** a macro-enabled document is uploaded
- **THEN** its text is extracted, no macro runs, and the document is marked as containing macros

### Requirement: Uploads wait in an encrypted short-lived spool

The system SHALL hold uploaded bytes only in an encrypted spool that is excluded from the write-ahead
log and base backups, SHALL delete them after successful extraction and in any case after 24 hours,
and SHALL ask for the file again when the spool was lost. Serves: NFO-004, FO-004.

#### Scenario: Extracted

- **WHEN** an uploaded file has been extracted
- **THEN** its spool row is gone

#### Scenario: Never processed

- **WHEN** an uploaded file has not been extracted after 24 hours
- **THEN** the sweep deletes it and the document shows `upload_expired`

#### Scenario: Not in backups

- **WHEN** a base backup taken while the spool held a file is restored
- **THEN** the spool is empty and the document shows `upload_lost`

### Requirement: Retry re-fetches from the source

The system SHALL fetch a connector's file again when an extraction is retried, and SHALL not keep
fetched bytes between attempts. Serves: NFO-004, NFO-009.

#### Scenario: Retry after a worker crash

- **WHEN** the worker crashes after fetching and before storing passages
- **THEN** the next attempt fetches the file again from the source

### Requirement: OpenDocument formats

The system SHALL extract OpenDocument text and spreadsheet files with heading and sheet anchors, under
the same XML and archive limits as other formats. Serves: FO-004, FO-001.

#### Scenario: ODT from a Nextcloud

- **WHEN** an ODT file is read
- **THEN** its passages carry heading paths

#### Scenario: Other OpenDocument types

- **WHEN** a presentation or drawing file is listed
- **THEN** it is skipped with `unsupported_type`
