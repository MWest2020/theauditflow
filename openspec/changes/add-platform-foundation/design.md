# Design: platform foundation

## Context

`add-demo` left the seams: `workspace_id` on every table, one database helper that takes a workspace
id, one auth dependency that returns `(workspace_id, actor)`, connectors that receive settings as an
object. This change fills them. ADR 0009 and 0010 apply.

## Goals / Non-Goals

Goals: two users in two workspaces cannot see each other's data, proven by tests that go through the
API and by a catalog check; a token can be created and revoked; a connector credential can be stored
and never read back; the event log answers "who started this scan".

Non-goals: anything a customer needs to connect a source themselves.

## Decisions

### Data model

`account` (owner of workspaces; quotas and billing attach here later) ← `workspace` ← tenant tables.
`app_user` (OIDC issuer and subject, e-mail, display name), `membership` (user, workspace, role),
`api_token`, `secret`, `event`, `deletion_tombstone`. An account is created on first sign-in. One
user can be a member of many workspaces.

Rejected: workspace without account (billing would need a migration of every row later).

### Row-level security

- Every tenant table: `ENABLE` and `FORCE ROW LEVEL SECURITY`, one policy
  `workspace_id = current_setting('app.workspace_id', true)::uuid`.
- The application connects as a role that owns no tables and has no `BYPASSRLS`. Migrations run as a
  separate owner role, only in the migrate entrypoint.
- The database helper opens a transaction and runs `SET LOCAL app.workspace_id`. Without it the
  setting is NULL and every policy is false: zero rows, nothing to forget.
- Catalog test: each table is in an explicit list of global tables (`account`, `app_user`, `job`,
  `deletion_tombstone`, migration bookkeeping) or has `workspace_id`, forced RLS and the policy.
- `job` stays global because the worker claims across workspaces; it holds ids and counters only
  (already tested in the demo). The API reads jobs through a workspace-filtered view.
- Membership lookup runs through one `SECURITY DEFINER` function with a fixed `search_path`.
- Cross-workspace access answers 404, not 403.

Rejected: schema or database per workspace (migrations and cost multiply with every client of a
consultancy); application-level filters only (one forgotten `WHERE` is a breach).

### Sign-in

Authorization code flow with PKCE, handled by the API. Opaque session cookie (`HttpOnly`, `Secure`,
`SameSite=Lax`), session row in PostgreSQL, CSRF token header on state changes. Issuer, client id and
client secret are configuration; any OIDC provider works.

Rejected: tokens in browser storage; a local password table.

### API tokens

Format `taf_<token-id>_<secret>`, 256 random bits. Stored: SHA-256 of the secret, workspace, creator,
scopes, expiry, last use. Shown once. `write` implies `read`. Admin actions are not available to
tokens. Effective permission is the lower of token scope and the creator's current role. Checked
against the database on every request, so revocation is immediate. Expiry default 90 days, at most 365.

### Event log

`event`: `id, workspace_id, at, actor_type, actor_id, action, object_type, object_id, request_id,
outcome`. Fixed codes and ids only. Application role may `INSERT` and `SELECT`; a trigger rejects
`UPDATE` and `DELETE` except from the retention job's role. Default retention 400 days; a setting
below 365 is refused.

### Secrets port

```
KmsPort.wrap(data_key, context) -> wrapped_key
KmsPort.unwrap(wrapped_key, context) -> data_key
```

Per secret a fresh 256-bit data key; AES-256-GCM over the value with workspace id and secret id as
associated data; data key wrapped by the key service. Stored: ciphertext, nonce, wrapped key, key
version, fingerprint, the user who entered it. Plaintext exists in worker memory for one use.
Adapters: OpenBao transit, in-memory for tests. The production adapter follows the hosting choice.

Connector credentials: a `source` row refers to a secret id. The demo's operator-configured sources
keep working through a settings provider with two implementations (environment, secrets port).

The key service credential is short-lived and renewed; `/readyz` reports time to expiry, because an
expired credential otherwise surfaces only when a scan needs a secret.

### Workspace deletion

A job deletes all tenant rows, then writes a tombstone (workspace id, time) to the database and as a
separate object in the backup store. The restore procedure replays tombstones before the instance
takes traffic. Backups expire after the retention period; the deletion dialog says so.

## Risks / Trade-offs

- RLS depends on `SET LOCAL` in every transaction. Mitigation: one helper, a lint rule against other
  database access, and the NULL default that returns nothing.
- One `SECURITY DEFINER` function is a deliberate hole. It is the only one and is reviewed.
- Removing the shared login breaks the demo URL for anyone without an account in the identity
  provider. Dev sign-in is limited to listed users.

## Migration Plan

1. Migration adds tables and policies; the seeded demo workspace gets an account and the first
   signed-in listed user as admin.
2. Deploy with OIDC configured; the shared password setting is rejected at start if still present.
3. Rollback: previous image and a down-migration that drops policies and new tables; demo data is
   synthetic and can be rescanned.

## Open Questions

- Identity provider in production, and whether users may register themselves. (Owner.)
