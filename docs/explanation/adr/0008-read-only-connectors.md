---
status: draft
last_reviewed: 2026-12-21
---

# 0008: Read-only by construction; claim only what can be shown

Decision status: proposed.

## Context

NFO-001 says all connectors request read-only scopes and the tool can change nothing. Google and
Microsoft offer read-only scopes. For Nextcloud app passwords no read-only scope is documented.

## Decision

- The connector contract has three operations: `check`, `list`, `fetch`. There is no write operation
  to call.
- Every source request goes through one client factory that refuses any host and method outside the
  connector's allow-list before sending. A contract test records all requests of the connector suite
  and fails on anything else.
- **Google Drive:** scope `drive.readonly` only. Enforced by Google.
- **Microsoft 365:** Graph read scopes only. Enforced by Microsoft.
- **Nextcloud:** `PROPFIND` and `GET` only (`REPORT` or `SEARCH` only if a later change needs them and
  adds them to the allow-list). Read-only rests on two things: the customer uses a dedicated account
  that receives read-only shares, and our client cannot send a write. The connection check reads the
  account's permissions on the root and warns when it could write. We do not say the credential is
  read-only.
- `drive.readonly` is a restricted scope: public use needs Google's verification and a recurring
  third-party security assessment. Until then the consent screen stays in Testing status with listed
  test users. The demo avoids consent altogether with a service account that has one folder shared to
  it as viewer.
- Connector order: operator-configured Drive and Nextcloud (demo); self-service Nextcloud, Google
  OAuth and upload; Microsoft 365; public Google Drive after verification.

## Rejected

- **State "read-only scopes" for all connectors.** Untrue for Nextcloud.
- **Refuse Nextcloud accounts that could write.** Blocks users whose administrator will not make a
  second account, for no gain in what our client can do. Open for the owner to reverse in production.
- **A general WebDAV library used as is.** Exposes write verbs one call away.

## Consequences

- The trust statement differs per connector and must be written per connector.
- Google verification is a calendar and budget item outside the code.
- The token endpoint needs `POST`; the allow-list names it separately from the source hosts.
