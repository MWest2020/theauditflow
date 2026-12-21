# workspace-access

## ADDED Requirements

### Requirement: Sign-in through OIDC

The system SHALL authenticate interactive users only through the OIDC authorization code flow with
PKCE against the configured issuer, and SHALL keep no local passwords. Serves: FO-024, FO-026, NFO-020.

#### Scenario: First sign-in creates user and account

- **WHEN** a person completes the flow with a valid ID token whose issuer and subject are unknown
- **THEN** the system creates a user and an account, starts a session and sets a cookie with `HttpOnly`, `Secure` and `SameSite=Lax`

#### Scenario: Tampered callback is refused

- **WHEN** the callback carries a `state` that does not match the stored value, or the code verifier fails
- **THEN** no session is created and the response is 400

#### Scenario: State change without CSRF token

- **WHEN** a request with a valid session cookie and without the CSRF header tries to change state
- **THEN** the response is 403 and nothing changes

### Requirement: Separate workspaces under one account

The system SHALL let a signed-in user create and manage several workspaces, each with its own
sources, documents, findings, members and tokens. Serves: FO-024.

#### Scenario: Create a second workspace

- **WHEN** a user with one workspace creates another
- **THEN** the user is admin of both and nothing created in one is listed in the other

#### Scenario: Listing shows memberships only

- **WHEN** a user lists workspaces
- **THEN** the list holds exactly the workspaces in which the user has a membership

### Requirement: Three roles

The system SHALL enforce exactly three roles per workspace from one permission table in code: `admin`
(everything, including members, tokens, secrets and deletion), `auditor` (read and write audit data,
start scans, decide) and `viewer` (read only). Serves: FO-026, FO-024, FO-016.

#### Scenario: Viewer cannot decide

- **WHEN** a viewer posts a decision or starts a scan
- **THEN** the response is 403 and nothing changes

#### Scenario: Last admin stays

- **WHEN** the only admin of a workspace is removed or demoted
- **THEN** the response is 409 and the membership is unchanged

#### Scenario: Endpoint without permission entry

- **WHEN** the test suite finds an endpoint without an entry in the permission table
- **THEN** `verify.sh` fails

### Requirement: Decisions name their author

The system SHALL store the signed-in user, or the token and its creator, as the actor of every
auditor decision. Serves: FO-016, NFO-005.

#### Scenario: Decision by a user

- **WHEN** an auditor records a decision
- **THEN** the decision row and the export name that user

### Requirement: Scoped API tokens

The system SHALL issue Bearer tokens bound to one workspace with scope `read` or `read` and `write`,
a mandatory expiry of at most 365 days, and revocation that takes effect on the next request.
Serves: NFO-020, FO-027.

#### Scenario: Secret shown once

- **WHEN** a member creates a token
- **THEN** the response contains the secret once, and no later response and no log line contains it

#### Scenario: Read token cannot write

- **WHEN** a token with scope `read` calls a state-changing endpoint
- **THEN** the response is 403

#### Scenario: Revocation is immediate

- **WHEN** a token is revoked and used again within one second
- **THEN** the response is 401

#### Scenario: Token never exceeds its creator

- **WHEN** the creator of a `write` token becomes viewer, or leaves the workspace
- **THEN** the token can read only, respectively is refused with 401

#### Scenario: Token in another workspace

- **WHEN** a valid token addresses a resource of a different workspace
- **THEN** the response is 404

### Requirement: Row-level isolation

The system SHALL enforce forced PostgreSQL row-level security on every table that carries
`workspace_id`, with an application database role that owns no tables and cannot bypass it.
Serves: FO-024, NFO-006.

#### Scenario: No workspace context, no rows

- **WHEN** a query runs in a transaction that did not set the workspace context
- **THEN** it returns zero rows from every tenant table and cannot insert into one

#### Scenario: Cross-workspace id guess

- **WHEN** a member of workspace A requests a document, finding or export of workspace B by id
- **THEN** the response is 404 and equals the response for an id that does not exist

#### Scenario: Table without policy fails the build

- **WHEN** a migration adds a table that is neither listed as global nor protected by `workspace_id`, forced row-level security and the policy
- **THEN** `verify.sh` fails

### Requirement: Workspace deletion

The system SHALL delete all rows of a workspace from the live database when an admin deletes it, and
SHALL record a content-free tombstone outside the database so that a restore from backup removes the
workspace again. Serves: NFO-007, NFO-013.

#### Scenario: Delete a workspace

- **WHEN** an admin confirms deletion
- **THEN** a job removes every tenant row of that workspace, its tokens stop working at once, and a tombstone with workspace id and time is written to the database and the backup store

#### Scenario: Restore replays deletions

- **WHEN** a backup taken before the deletion is restored by the documented procedure
- **THEN** the workspace is absent before the instance accepts traffic

#### Scenario: Deletion states what remains

- **WHEN** an admin opens the deletion dialog
- **THEN** it states that backups keep the data for at most the backup retention period and that content-free event records stay until their retention ends
