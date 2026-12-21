# demo-runtime

## ADDED Requirements

### Requirement: Shared demo login

The system SHALL require a session, obtained with one shared password from operator configuration, or
one operator-set bearer token, for every endpoint except liveness, the login page and static assets.
Serves: NFO-020 (demo form), FO-027.

#### Scenario: No session

- **WHEN** an endpoint under `/v1` is called without session or token
- **THEN** the response is 401

#### Scenario: Login

- **WHEN** the correct password is posted
- **THEN** a session cookie with `HttpOnly`, `Secure` and `SameSite=Lax` is set

#### Scenario: Repeated wrong password

- **WHEN** five wrong passwords arrive within a minute
- **THEN** further attempts are delayed

### Requirement: Sign-in through the cluster's login proxy

The system SHALL offer, as an alternative to the shared password, a mode in which the cluster's
login proxy signs people in with OIDC and passes the user's e-mail address; the system SHALL then
accept only that header, optionally restricted to a configured list of addresses, and the
deployment SHALL allow traffic to the API only from the proxy. Serves: NFO-020 (demo form).

#### Scenario: Header missing

- **WHEN** `AUTH_MODE=forwarded_user` and a `/v1` request arrives without the user header
- **THEN** the response is 401

#### Scenario: User not on the list

- **WHEN** the header names an address outside `ALLOWED_USERS`
- **THEN** the response is 401

### Requirement: One workspace, workspace id everywhere

The system SHALL run with one seeded workspace and SHALL carry a non-null `workspace_id` on every
table. Serves: FO-024 (groundwork).

#### Scenario: Table without workspace id

- **WHEN** a migration adds a table without `workspace_id`
- **THEN** `verify.sh` fails

### Requirement: Background jobs in PostgreSQL

The system SHALL run scans as jobs stored in PostgreSQL with a renewed lease, retry on failure up to
three attempts, progress counters, and rows that hold only ids, counters and codes. Serves: NFO-009.

#### Scenario: Start returns at once

- **WHEN** a scan is started
- **THEN** the response is 202 with an id within one second

#### Scenario: Worker killed

- **WHEN** the worker is killed while holding a job
- **THEN** the job is claimed again after the lease expires and is never `running` without a live lease

### Requirement: Documented API

The system SHALL describe every endpoint in a generated OpenAPI 3.1 document whose committed copy is
checked for drift, and SHALL answer errors as `application/problem+json` with a stable code.
Serves: FO-027, NFO-018.

#### Scenario: Drift

- **WHEN** the generated document differs from the committed copy
- **THEN** `verify.sh` fails

### Requirement: One image, declarative dev deployment

The system SHALL ship as one container image with entrypoints for API, worker and migration, running
as non-root on a read-only root filesystem, with kustomize manifests for the dev cluster that pin
images by digest, deny network traffic by default and contain no credential. Serves: NFO-008, NFO-006.

#### Scenario: Manifest check

- **WHEN** a manifest uses an image tag without digest, holds Secret data or lacks `runAsNonRoot`
- **THEN** `verify.sh` fails

#### Scenario: Health

- **WHEN** the database is unreachable
- **THEN** `/healthz` is 200 and `/readyz` is 503

#### Scenario: Reachable only behind the login

- **WHEN** the dev hostname is requested without a session
- **THEN** only the login page, static assets and `/healthz` answer
