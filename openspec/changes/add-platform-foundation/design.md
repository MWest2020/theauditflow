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
`app_user` (OIDC issuer and subject, e-mail, display name), `membership` (user, workspace, role:
`owner`, `consultant`, `auditor`, `viewer`),
`api_token`, `secret`, `event`, `deletion_tombstone`. An account is created on first sign-in. One
user can be a member of many workspaces.

Roles (owner's direction, 2026-12-22): `owner` everything in the workspace including members and the
audit log; `consultant` reads, decides, changes actions, chooses primaries, starts scans, exports;
`auditor` reads, exports, reads the audit log and confirms or disputes decisions, never decides;
`viewer` reads and exports. Confirmations are rows in the append-only `decision` table
(`field = confirmation`, `basis` = the state confirmed), so they share its trigger and history.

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
- Membership lookup needs no `SECURITY DEFINER` function: the `membership` policy shows the rows of
  the current workspace and the signed-in user's own rows (`app.user_id`), so a user's workspaces can
  be listed without seeing anyone else's. (Changed during build, 2026-12-22: `FORCE` also binds a
  definer function owned by the table owner, so the function would have seen nothing.)
- Cross-workspace access answers 404, not 403.
- Built so far without the separate owner role: the application role owns the tables, is not a
  superuser and has no `BYPASSRLS`, so `FORCE` binds it. A separate migration role needs a second
  managed database role in the cluster; until then the gap is that the application role could
  disable RLS on its own tables.

Rejected: schema or database per workspace (migrations and cost multiply with every client of a
consultancy); application-level filters only (one forgotten `WHERE` is a breach).

### Sign-in

Authorization code flow with PKCE, done by a login proxy in front of the API (oauth2-proxy in dev,
`--code-challenge-method=S256`), which keeps the session in an `HttpOnly`, `Secure`, `SameSite=Lax`
cookie and passes the ID token upstream as `Authorization: Bearer`. The API verifies that token on
every request itself (signature against the issuer's JWKS, issuer, audience = the client id, expiry)
and takes the user from `iss` + `sub`; the e-mail address is display only and links a user added by
e-mail at first sign-in only when the token marks it verified. Browser writes must carry the
instance's own `Origin`. Issuer, client id and JWKS address are configuration; any OIDC provider works.

Changed during build (2026-12-22): the design had the API run the code flow with its own session
table and CSRF header. The proxy already does the flow for every app in the cluster; verifying the
token in the API removes the trust in proxy headers, which was the risk. An own flow remains possible
behind the same verifier when the product leaves the cluster.

Rejected: tokens in browser storage; a local password table; trusting `X-Forwarded-Email`.

### API tokens

Format `taf_<token-id>_<secret>`, 256 random bits. Stored: SHA-256 of the secret, workspace, creator,
scopes, expiry, last use. Shown once. `write` implies `read`. Owner actions are not available to
tokens. Effective permission is the lower of token scope and the creator's current role. Checked
against the database on every request, so revocation is immediate. Expiry default 90 days, at most 365.

### Event log

`event`: `id, workspace_id, at, actor_type, actor_id, action, object_type, object_id, request_id,
outcome`. Fixed codes and ids only. Application role may `INSERT` and `SELECT`; a trigger rejects
`UPDATE`, and `DELETE` unless the retention job marked its transaction (`app.event_retention`) and
the event is older than 365 days: the floor is in the database. Default retention 400 days; a
setting below 365 is refused at start. Readable by owners and auditors.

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

1. Migration adds tables and policies; the addresses in `DEMO_WORKSPACE_OWNERS` become owners of the
   seeded demo workspace, linked at their first sign-in.
2. Deploy with OIDC configured; the shared password setting is rejected at start if still present.
3. Rollback: previous image and a down-migration that drops policies and new tables; demo data is
   synthetic and can be rescanned.

## Open Questions

- Identity provider in production, and whether users may register themselves. (Owner.)
