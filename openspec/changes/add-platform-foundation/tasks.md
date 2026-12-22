# Tasks: add-platform-foundation

## 1. Isolation

- [x] 1.1 Owner role and application role (no table ownership, no `BYPASSRLS`) (migration role owns the schema, `MIGRATION_DATABASE_URL`; the application role has row access only and cannot disable or un-force RLS, tests in `tests/test_db_roles.py`, 2026-12-22)
- [x] 1.2 Tables `account`, `app_user`, `membership`, `session`; attach the demo workspace to an account (no `session` table: the login proxy keeps the session)
- [x] 1.3 Policies and forced RLS on every tenant table; helper sets `app.workspace_id`
- [x] 1.4 Membership lookup function; workspace-filtered job view (membership policy with the user's own rows instead of a definer function; the API reads no jobs)
- [x] 1.5 Catalog test and cross-workspace API tests (read, write, id guess give 404)
- [ ] 1.6 Extend `verify.sh` with the catalog test and the lint rule against direct database access (catalog test runs in pytest; the lint rule is open)

## 2. Sign-in, roles, tokens

- [x] 2.1 OIDC code flow with PKCE, session, CSRF header, sign-out; remove shared login and operator token (flow and session in the login proxy, ID token verified by the API; `Origin` check on writes; shared login kept for local development only)
- [x] 2.2 Workspace create, list, rename; membership add, change, remove; last-admin guard (last-owner guard)
- [x] 2.3 Permission table; test every endpoint against every role
- [ ] 2.4 API tokens: create, list, revoke, expiry, last use, scope check
- [x] 2.5 Decisions record the acting user
- [x] 2.6 Extend `verify.sh` with the permission matrix and token tests (matrix in pytest; token tests wait for 2.4)

## 3. Event log

- [x] 3.1 `event` table, grants, trigger
- [ ] 3.2 Emit events from sign-in, workspace, membership, token, secret, source, scan, decision and export code paths (sign-in as first request per session and workspace, workspace, membership, scan, decision, confirmation, primary choice, export and refusals done; token, secret and source wait for those features)
- [x] 3.3 List endpoint for admins; retention job; start-up check on the retention setting (owners and auditors)
- [x] 3.4 Extend `verify.sh` with immutability and content scan tests

## 4. Secrets port

- [ ] 4.1 `KmsPort`, in-memory adapter, OpenBao transit adapter
- [ ] 4.2 `secret` table, envelope encryption, write and delete endpoints
- [ ] 4.3 Settings provider for connectors: environment and secrets port
- [ ] 4.4 Re-wrap job; readiness check with credential expiry
- [ ] 4.5 Extend `verify.sh`: no response schema with a secret value; log scan; wrong-context decryption fails

## 5. Deletion and transport

- [ ] 5.1 Workspace deletion job and tombstones
- [ ] 5.2 `docs/how-to/restore-database.md` with tombstone replay; run it once in dev and record the result
- [ ] 5.3 Production configuration checks: TLS 1.3 minimum, database TLS, HSTS
- [ ] 5.4 Dev user list and banner
- [ ] 5.5 Extend `verify.sh` with deletion and configuration tests

## 6. Docs

- [ ] 6.1 `docs/reference/api.md`: authentication, scopes; `docs/reference/data-model.md`: global tables and why
- [ ] 6.2 `docs/how-to/deploy-dev.md`: Keycloak client, transit key and policy
- [ ] 6.3 Update `docs/reference/roadmap.yml` and `docs/reference/coverage.md`
- [ ] 6.4 Extend `verify.sh` if a new docs check is needed; otherwise state "none" in the PR
