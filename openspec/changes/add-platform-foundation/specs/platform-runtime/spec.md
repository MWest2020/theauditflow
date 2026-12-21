# platform-runtime

## ADDED Requirements

### Requirement: Readiness covers every dependency

The system SHALL report ready only when the database answers, the schema is at the version the code
expects, and the key service is reachable with a valid credential. Serves: NFO-012, NFO-003.

#### Scenario: Migrations behind

- **WHEN** the database schema is older than the code expects
- **THEN** readiness is 503

#### Scenario: Key service unreachable

- **WHEN** the key service does not answer
- **THEN** liveness is 200 and readiness is 503

### Requirement: Transport security

The system SHALL accept external connections only over TLS 1.3 or newer in production configuration,
SHALL connect to the database over TLS, and SHALL send HSTS; the dev environment MAY differ and
SHALL say where in `docs/reference/hosting.md`. Serves: NFO-002.

#### Scenario: Old protocol

- **WHEN** a client offers at most TLS 1.2 to a production endpoint
- **THEN** the handshake fails

#### Scenario: Database without TLS

- **WHEN** production configuration names a database connection without TLS
- **THEN** the process exits at start with a configuration error

### Requirement: Runs with three dependencies

The system SHALL run with only PostgreSQL, an OIDC issuer and a key service as stateful or external
dependencies besides the model endpoint, so that the same image serves dev, production and a
customer's own cluster. Serves: NFO-008, NFO-006.

#### Scenario: Minimal start

- **WHEN** the image starts with those dependencies configured and no other service
- **THEN** migrations apply, the API reports ready and the worker claims jobs

### Requirement: Dev is limited to listed users

The system SHALL restrict sign-in on an instance whose data class is `synthetic` to users on a
configured list, and SHALL keep the synthetic-data banner. Serves: NFO-006, NFO-007.

#### Scenario: Unlisted user

- **WHEN** a person not on the list completes OIDC sign-in on the dev instance
- **THEN** no session is created
