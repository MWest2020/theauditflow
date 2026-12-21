# secrets-port

## ADDED Requirements

### Requirement: Envelope encryption through a KMS port

The system SHALL encrypt every customer credential with a per-secret AES-256-GCM data key that is
wrapped by a key held in an external key service, reached through one port with replaceable adapters,
and SHALL bind the ciphertext to its workspace and secret id as associated data.
Serves: NFO-003, NFO-002.

#### Scenario: Stored form

- **WHEN** a secret is stored
- **THEN** the database row holds ciphertext, nonce, wrapped data key and key version, and no plaintext

#### Scenario: Ciphertext moved to another workspace

- **WHEN** a secret row is copied under a different workspace id and decrypted
- **THEN** decryption fails

#### Scenario: Adapter swap

- **WHEN** the in-memory adapter replaces the OpenBao adapter in tests
- **THEN** all callers work unchanged

### Requirement: Write-only in the API

The system SHALL accept secret values on write and SHALL return only metadata (fingerprint, creation
time, key version, who entered it) on every read. Serves: NFO-003.

#### Scenario: Read after write

- **WHEN** an admin stores a secret and reads the resource
- **THEN** the response holds the last four characters, creation time and the entering user, and not the value

#### Scenario: Contract check

- **WHEN** the OpenAPI document contains a response schema with a secret value field
- **THEN** `verify.sh` fails

### Requirement: Connector credentials per workspace

The system SHALL store the credential of a source as a secret of its workspace, recorded with the
user who entered it, and SHALL hand it to the connector in memory for the duration of one job.
Serves: NFO-003, FO-001, FO-003.

#### Scenario: Scan uses a stored credential

- **WHEN** a scan starts for a source whose credential is stored through the secrets port
- **THEN** the worker decrypts it for that job only and it appears in no job row, log line or event

#### Scenario: Credential removed

- **WHEN** an admin deletes a source's credential
- **THEN** the source shows `credential_missing` and its next scan step is skipped with that reason

#### Scenario: Operator-configured source

- **WHEN** a source of the demo workspace is configured by the operator
- **THEN** it keeps working without a stored secret and is marked "configured by operator"

### Requirement: Secrets never reach logs or events

The system SHALL keep secret values out of logs, events, error messages and job rows. Serves: NFO-003.

#### Scenario: Log scan

- **WHEN** the full test run finishes and its logs are searched for every secret value the tests stored
- **THEN** no match is found

#### Scenario: Error while using a secret

- **WHEN** an operation that uses a secret fails
- **THEN** the error names the secret id and not its value

### Requirement: Fail closed without the key service

The system SHALL report not ready when the key service is unreachable or its credential is close to
expiry, and SHALL fail operations that need a secret with a retryable error instead of falling back.
Serves: NFO-003, NFO-012.

#### Scenario: Key service down

- **WHEN** the key service does not answer
- **THEN** `/readyz` is 503 and a job that needs a secret is retried later, not failed permanently

#### Scenario: Credential about to expire

- **WHEN** the key service credential expires within the warning period and cannot be renewed
- **THEN** `/readyz` reports it

### Requirement: Rotation and deletion

The system SHALL re-wrap stored data keys after a key rotation in the key service and SHALL delete a
secret's row when the secret or its workspace is deleted. Serves: NFO-003, NFO-007.

#### Scenario: Rotation

- **WHEN** the wrapping key has a new version and the re-wrap job runs
- **THEN** every secret records the new key version and still decrypts

#### Scenario: Deletion

- **WHEN** an admin deletes a secret
- **THEN** its row is gone
