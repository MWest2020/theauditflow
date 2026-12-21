# outbound-guard

## ADDED Requirements

### Requirement: No request to internal addresses

The system SHALL refuse a request to a customer-supplied host when the scheme is not `https`, the
port is not allowed, or any resolved address is loopback, private, link-local, carrier-grade NAT,
unique-local, multicast, unspecified, a mapped form of those, or a metadata address.
Serves: NFO-001 (no NFO covers server-side request forgery).

#### Scenario: Private address

- **WHEN** an admin connects a Nextcloud whose name resolves to a private address
- **THEN** the connect is refused with code `address_not_allowed` and no connection is opened

#### Scenario: IPv6 mapped address

- **WHEN** the name resolves to an IPv4-mapped IPv6 form of a loopback address
- **THEN** the request is refused

#### Scenario: Plain http

- **WHEN** the URL uses `http`
- **THEN** the request is refused

### Requirement: The checked address is the one used

The system SHALL connect to the address it checked, using the original name for TLS verification and
the host header. Serves: NFO-001.

#### Scenario: Rebinding

- **WHEN** a name resolves to a public address at check time and to a private address a moment later
- **THEN** the connection goes to the public address or fails, and never reaches the private one

### Requirement: Redirects are re-checked

The system SHALL follow at most three redirects, only to the same host, each checked by the same rules.
Serves: NFO-001.

#### Scenario: Redirect to an internal host

- **WHEN** the server answers with a redirect to another host or to an internal address
- **THEN** the request fails with `redirect_not_allowed`

### Requirement: Bounded responses

The system SHALL cap response size, header size and total time for every source request.
Serves: NFO-001, NFO-012.

#### Scenario: Endless response

- **WHEN** a server keeps sending data beyond the size cap
- **THEN** the connection is closed and the entry is skipped with `too_large`

### Requirement: Internal targets only by deployment configuration

The system SHALL allow requests to internal ranges only when the deployment's operator configuration
lists them, never by a workspace setting. Serves: NFO-008, NFO-001.

#### Scenario: Self-hosted next to a Nextcloud

- **WHEN** a deployment lists one internal range and an admin connects a server in it
- **THEN** the connect succeeds, and a server in any other internal range is still refused

### Requirement: Network policy as second layer

The system SHALL deploy the worker with a network policy that denies egress to cluster, service and
private ranges except its named dependencies. Serves: NFO-001, NFO-006.

#### Scenario: Guard bypassed in a test

- **WHEN** a test pod with the worker's labels opens a connection to an internal service that is not a named dependency
- **THEN** the connection is dropped
