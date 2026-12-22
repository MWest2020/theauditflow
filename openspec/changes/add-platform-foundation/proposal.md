# Add platform foundation

## Why

The demo has one workspace, one shared password and credentials in operator configuration. Nothing of
that is safe for a second organisation. Before any customer document enters the system it needs
tenant isolation enforced by the database, named users, tokens that can be revoked, a record of who
did what, and encrypted storage for the credentials customers will hand over.

Serves: FO-024, FO-026 (roles only), FO-027, NFO-002, NFO-003, NFO-005, NFO-006, NFO-018, NFO-020.

## What Changes

- **BREAKING** The operator bearer token and the proxy-header sign-in are removed. Users sign in through
  OIDC (Keycloak in dev); the API verifies the ID token itself; scripts use API tokens. The shared
  password stays for local development only and is refused with customer data.
- Accounts, workspaces, memberships with four roles: owner, consultant, auditor (reads and confirms,
  never decides), viewer (owner's direction, 2026-12-22).
- Auditor confirmations of decisions, recorded with the auditor; outdated when the decision changes.
- API tokens bound to one workspace, scope `read` or `read` + `write`, mandatory expiry, immediate revocation.
- Forced PostgreSQL row-level security on every tenant table; the tables already carry `workspace_id`.
- Decisions record the signed-in user instead of `demo`.
- Append-only event log, kept at least 12 months.
- Secrets port: envelope encryption through a KMS port (OpenBao transit adapter in dev), write-only API.
- Connector credentials stored per workspace through the secrets port, each with the user who entered
  it. Operator-configured sources remain possible for the demo workspace.
- Workspace deletion with tombstones that survive a database restore.
- Transport rules for production configuration (TLS 1.3, database TLS).

Out of scope: customer-facing connection screens, OAuth for Google, SSRF guard, upload
(`add-source-onboarding`); SAML and Entra ID, BYOK for LLM keys, billing and tier limits, e-mail
notification, the production environment (later phases).

## Capabilities

### New Capabilities

- `workspace-access`: sign-in, workspaces, roles, API tokens, row-level isolation, workspace deletion.
- `event-log`: append-only record of actions.
- `secrets-port`: encrypted storage of customer credentials, including connector credentials.
- `platform-runtime`: readiness with key service, transport security, synthetic-only marking of dev.

### Modified Capabilities

- `demo-runtime`: the shared demo login requirement is removed.

## Impact

- Migrations add users, memberships, tokens, secrets, events and policies; existing demo rows keep
  their `workspace_id`, no data moves.
- Every endpoint gets an entry in the permission table; the OpenAPI document changes (auth schemes).
- `verify.sh` gains the row-level security catalog check, the permission matrix test and the log scan.
- Needs from the owner: a Keycloak client for dev, a transit key and policy in OpenBao, and the
  choice of identity provider for production.
