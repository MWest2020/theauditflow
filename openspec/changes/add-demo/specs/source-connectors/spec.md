# source-connectors

## ADDED Requirements

### Requirement: One connector contract

The system SHALL reach every document source through one contract with exactly three operations,
`check`, `list` and `fetch`, and the pipeline SHALL not depend on which connector it talks to.
Serves: NFO-016.

#### Scenario: A new connector needs no pipeline change

- **WHEN** a test registers a fourth connector that implements the contract
- **THEN** a scan reads its documents without any change outside the connector module

#### Scenario: Settings are passed in

- **WHEN** a connector is constructed
- **THEN** it receives its settings as an object and reads no environment variable itself

### Requirement: Connectors cannot write

The system SHALL give connectors no write operation and SHALL send source requests only through a
client that refuses any host and method pair outside the connector's allow-list before the request
leaves the process. Serves: NFO-001, FO-001, FO-003.

#### Scenario: Write verb is refused

- **WHEN** code asks the client for PUT, POST, DELETE, PATCH, MKCOL, MOVE, COPY, PROPPATCH or LOCK on a source host
- **THEN** the client raises and no request is sent

#### Scenario: Whole suite stays inside the allow-list

- **WHEN** the connector test suite has run against the recording fake servers
- **THEN** the recorded requests contain only `GET` on the Drive API host, `POST` on the token endpoint, and `PROPFIND` and `GET` on the Nextcloud host

### Requirement: Google Drive source for the demo

The system SHALL read one Google Drive folder, recursively, as a service account that requests only
the `drive.readonly` scope, fetching binary files as they are and Google Docs and Sheets through
export to DOCX and XLSX. Serves: FO-003, NFO-001.

#### Scenario: Folder with a Google Doc and a PDF

- **WHEN** the shared folder holds a Google Doc and a PDF
- **THEN** both are listed with name, path, modified time, size where given, author and revision marker, and both are read

#### Scenario: Scope requested

- **WHEN** the connector asks for an access token
- **THEN** the requested scope is exactly `drive.readonly`

#### Scenario: Unsupported Google type

- **WHEN** the folder holds a Google Form or a shortcut
- **THEN** it is counted as skipped with reason `unsupported_type`

### Requirement: Nextcloud source for the demo

The system SHALL read one Nextcloud folder, recursively, over WebDAV with a dedicated account and app
password, using only `PROPFIND` with depth 1 and `GET`, and SHALL report when that account holds
permissions that would allow writing. Serves: FO-001, NFO-001.

#### Scenario: Read-only share

- **WHEN** the configured root is a read-only share
- **THEN** `check` reports reachable, root visible, and "account cannot write"

#### Scenario: Account could write

- **WHEN** the root's permission property includes a write, create or delete flag
- **THEN** `check` reports a warning "account could write; this client cannot", and the scan continues

#### Scenario: Wrong password

- **WHEN** the server answers 401
- **THEN** the source stops at once with `auth_failed` and no retry is sent

#### Scenario: Hostile listing response

- **WHEN** a `PROPFIND` response contains a DTD or exceeds the size cap
- **THEN** it is refused and the folder is counted as skipped with reason `fetch_error`

### Requirement: Local folder source

The system SHALL read a directory named in operator configuration through the same contract, off by
default. Serves: FO-004, NFO-016.

#### Scenario: Fallback

- **WHEN** the folder source is enabled and points at the bundled synthetic set
- **THEN** a scan produces the same documents as the Drive and Nextcloud sources together

### Requirement: Connector settings come from the operator

The system SHALL take connector hosts, folders and credentials only from operator configuration in
this change, and SHALL offer no API or form that accepts a source URL. Serves: NFO-001.

#### Scenario: No endpoint accepts a URL

- **WHEN** the OpenAPI document is inspected
- **THEN** no request schema contains a source host, URL or credential

### Requirement: Scan counts per source

The system SHALL record per source and scan how many entries were seen, read and skipped, with skipped
entries counted per reason from a fixed list (`unsupported_type`, `too_large`, `no_text_layer`,
`empty`, `encrypted`, `parse_error`, `fetch_error`, `rate_limited`, `duplicate_exact`).
Serves: FO-006, FO-030, NFO-010.

#### Scenario: Scanned PDF and image

- **WHEN** a source holds a PDF without a text layer and a PNG
- **THEN** the counts show two skipped, one `no_text_layer` and one `unsupported_type`, and seen equals read plus skipped

#### Scenario: Nothing read

- **WHEN** a source is reachable and zero documents were read
- **THEN** the source shows a warning, not a success mark

#### Scenario: Rate limit

- **WHEN** a source answers 429 or 503 with `Retry-After`
- **THEN** the request is retried after that delay, at most three times, and then counted as `rate_limited`
