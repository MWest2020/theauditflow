---
status: draft
last_reviewed: 2026-12-21
---

# 0010: Customer credentials: envelope encryption through a KMS port, write-only

Decision status: proposed.

## Context

Customers hand over app passwords, refresh tokens and later model keys (NFO-003, FO-022). The sheet
names a platform secret store. The runtime must be the same in dev, production and self-hosted
(ADR 0001).

## Decision

- Each secret is encrypted with its own 256-bit data key (AES-256-GCM), with workspace id and secret
  id as associated data. The data key is wrapped by a key that never leaves a key service.
- The key service is reached through a port. Adapters: OpenBao transit (dev), in-memory (tests), and
  the production host's key service or a managed OpenBao (ADR 0011).
- The API accepts a secret and returns a fingerprint, creation time and who entered it. No endpoint,
  log line, event or job row returns or contains the value. A contract check enforces the first.
- Plaintext exists in worker memory for one use.
- The service's own credential for the key service is short-lived and renewed; readiness reports its
  remaining lifetime.

## Rejected

- **A key in an environment variable encrypting database columns.** The key sits next to the data in
  every backup of the deployment configuration and cannot be rotated without downtime.
- **Database-native column encryption with the key in the database session.** The key reaches the
  database server and its logs.
- **A platform-specific secret store called directly.** Breaks self-hosting.
- **Storing secrets in the key service itself.** Ties data layout to one product; envelope encryption
  needs only wrap and unwrap.

## Consequences

- No key service, no scans of sources that need a secret. The system fails closed.
- Loss of the wrapping key loses every stored credential. Customers re-enter them; no document data
  depends on that key except the upload spool.
- The demo uses none of this: its credentials are operator-set and never enter the database.
