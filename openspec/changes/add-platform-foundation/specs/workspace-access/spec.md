# workspace-access

## ADDED Requirements

### Requirement: Sign-in through OIDC

The system SHALL authenticate interactive users only through the OIDC authorization code flow with
PKCE against the configured issuer, SHALL take the user from an ID token whose signature, issuer,
audience and expiry it has verified itself, and SHALL keep no local passwords outside local
development. No request header other than a verified token names a user. Serves: FO-024, FO-026, NFO-020.

#### Scenario: First sign-in creates user and account

- **WHEN** a request carries a valid ID token whose issuer and subject are unknown
- **THEN** the system creates a user and an account and answers as that user

#### Scenario: Token not for this client

- **WHEN** a request carries a token issued to another client, by another issuer, expired, or signed with another key
- **THEN** the response is 401 and nothing is created

#### Scenario: Header without a token

- **WHEN** a request names a user only in a header such as `X-Forwarded-Email`
- **THEN** the response is 401

#### Scenario: Added member links on a verified address only

- **WHEN** an owner added an e-mail address and a person signs in with that address marked unverified
- **THEN** the response is 401 and the membership stays unlinked

#### Scenario: State change from another origin

- **WHEN** a browser request with a valid sign-in and an `Origin` other than the instance's tries to change state
- **THEN** the response is 403 and nothing changes

### Requirement: Separate workspaces under one account

The system SHALL let a signed-in user create and manage several workspaces, each with its own
sources, documents, findings, members and tokens. Serves: FO-024.

#### Scenario: Create a second workspace

- **WHEN** a user with one workspace creates another
- **THEN** the user is owner of the new one, keeps their role in the first, and nothing created in one is listed in the other

#### Scenario: Listing shows memberships only

- **WHEN** a user lists workspaces
- **THEN** the list holds exactly the workspaces in which the user has a membership

### Requirement: Four roles

The system SHALL enforce exactly four roles per workspace from one permission table in code: `owner`
(everything in the workspace, including members, roles and the audit log), `consultant` (read, decide,
change actions, choose primary documents, start scans, export), `auditor` (read, export, read the
audit log, confirm or dispute decisions; never decide) and `viewer` (read and export). Every endpoint
SHALL name one permission. Serves: FO-026, FO-024, FO-016.

#### Scenario: Viewer cannot decide

- **WHEN** a viewer posts a decision or starts a scan
- **THEN** the response is 403, nothing changes, and the audit log holds the refusal

#### Scenario: Auditor confirms but does not decide

- **WHEN** an auditor posts a decision
- **THEN** the response is 403; a confirmation by the same auditor is recorded with their name

#### Scenario: Last owner stays

- **WHEN** the only owner of a workspace is removed or given another role
- **THEN** the response is 409 and the membership is unchanged

#### Scenario: Endpoint without permission entry

- **WHEN** the test suite finds an endpoint without an entry in the permission table
- **THEN** `verify.sh` fails

#### Scenario: Every endpoint against every role

- **WHEN** the test suite calls every workspace endpoint as each of the four roles
- **THEN** each call the role's permissions allow passes the permission check and every other call is 403

### Requirement: Auditor confirmations

The system SHALL let an auditor confirm or dispute (with a note) the effective decision on a
requirement or contradiction, append-only, recording the auditor and the state confirmed, and SHALL
show a confirmation as outdated once the decision changed after it. Serves: FO-016, NFO-005.

#### Scenario: Decision changes after confirmation

- **WHEN** an auditor confirmed a requirement in state `minor` and a consultant then decides `conform`
- **THEN** the requirement shows the confirmation as outdated, with the auditor's name and time kept

### Requirement: Decisions name their author

The system SHALL store the signed-in user, or the token and its creator, as the actor of every
auditor decision. Serves: FO-016, NFO-005.

#### Scenario: Decision by a user

- **WHEN** a consultant records a decision
- **THEN** the decision row and the export name that user

### Requirement: Scoped API tokens

The system SHALL issue Bearer tokens bound to one workspace with scope `read` or `read` and `write`,
a mandatory expiry of at most 365 days, and revocation that takes effect on the next request.
Serves: NFO-020, FO-027.

#### Scenario: Secret shown once

- **WHEN** an owner creates a token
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

The system SHALL delete all rows of a workspace from the live database when an owner deletes it, and
SHALL record a content-free tombstone outside the database so that a restore from backup removes the
workspace again. Serves: NFO-007, NFO-013.

#### Scenario: Delete a workspace

- **WHEN** an owner confirms deletion
- **THEN** a job removes every tenant row of that workspace, its tokens stop working at once, and a tombstone with workspace id and time is written to the database and the backup store

#### Scenario: Restore replays deletions

- **WHEN** a backup taken before the deletion is restored by the documented procedure
- **THEN** the workspace is absent before the instance accepts traffic

#### Scenario: Deletion states what remains

- **WHEN** an owner opens the deletion dialog
- **THEN** it states that backups keep the data for at most the backup retention period and that content-free event records stay until their retention ends
