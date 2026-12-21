# source-onboarding

## ADDED Requirements

### Requirement: Connect a Nextcloud source

The system SHALL let a workspace admin connect a Nextcloud server by URL, user name and app password,
SHALL check the connection before saving, and SHALL state plainly what read-only rests on: a
dedicated account with read-only shares, and a client that sends only `PROPFIND` and `GET`.
Serves: FO-001, NFO-001.

#### Scenario: Successful connect

- **WHEN** an admin submits valid settings for a read-only share
- **THEN** the source is saved, the app password is stored through the secrets port, and the check result shows the visible roots

#### Scenario: Write-capable account

- **WHEN** the account's permissions on the root would allow writing
- **THEN** the source is saved with a lasting warning "this account could write; the product cannot", and guidance to use a dedicated read-only account

#### Scenario: Check fails

- **WHEN** the server refuses the credentials or is unreachable
- **THEN** nothing is saved and the response gives a reason code

#### Scenario: Wording

- **WHEN** the screen or docs describe the Nextcloud connection
- **THEN** they do not say the credential is restricted to read-only by the server

### Requirement: Connect Google Drive through OAuth

The system SHALL let a user connect Google Drive through OAuth requesting only `drive.readonly`,
SHALL store the refresh token through the secrets port, and SHALL let the user choose the folders to
read. Serves: FO-003, NFO-001.

#### Scenario: Consent and folder choice

- **WHEN** a user completes consent and selects one folder
- **THEN** a source exists for that folder, and listing shows only entries under it

#### Scenario: Scope

- **WHEN** the authorisation request is built
- **THEN** its only Drive scope is `drive.readonly`

#### Scenario: Token stops working

- **WHEN** a refresh attempt is refused
- **THEN** the source shows `reauthorisation_needed`, scans skip it with that reason, and no retry loop starts

#### Scenario: Testing status is stated

- **WHEN** the consent screen is in Testing status
- **THEN** the connect page says that only listed test users can connect and that reconnection will be needed periodically

### Requirement: Upload as a source

The system SHALL accept uploads of PDF, DOCX, XLSX, TXT, MD, ODT and ODS files within configured size
limits as a source that follows the connector contract. Serves: FO-004, NFO-016.

#### Scenario: Upload and scan

- **WHEN** an auditor uploads three files and starts a scan
- **THEN** they appear as documents of the upload source with name, size and upload time

#### Scenario: Wrong type

- **WHEN** a file's content does not match an accepted type, whatever its extension
- **THEN** the upload is refused with 415 and nothing is stored

### Requirement: Any number of sources

The system SHALL impose no fixed technical limit on the number of sources per workspace.
Serves: FO-001.

#### Scenario: Many sources

- **WHEN** a workspace has twenty sources
- **THEN** a scan processes all of them and reports counts per source

### Requirement: Replace and remove

The system SHALL let an admin replace a source's credential without losing its documents or rules,
and remove a source, which deletes its credential at once and, on request, its documents.
Serves: FO-001, FO-003, NFO-003.

#### Scenario: Remove with documents

- **WHEN** an admin removes a source and chooses to delete its documents
- **THEN** the credential, documents, passages and quotes from that source are deleted, and findings that relied on them show "evidence removed"

### Requirement: First use is guided by the empty state

The system SHALL show, while a workspace has no source, the three steps connect, choose folders and
start a scan on the main screen, without a separate wizard. Serves: FO-025, NFO-019.

#### Scenario: New workspace

- **WHEN** an admin opens a workspace without sources
- **THEN** the screen shows the three steps and connecting a source takes at most three clicks plus the form
