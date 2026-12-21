# Tasks: add-platform-foundation

## 1. Isolation

- [ ] 1.1 Owner role and application role (no table ownership, no `BYPASSRLS`)
- [ ] 1.2 Tables `account`, `app_user`, `membership`, `session`; attach the demo workspace to an account
- [ ] 1.3 Policies and forced RLS on every tenant table; helper sets `app.workspace_id`
- [ ] 1.4 Membership lookup function; workspace-filtered job view
- [ ] 1.5 Catalog test and cross-workspace API tests (read, write, id guess give 404)
- [ ] 1.6 Extend `verify.sh` with the catalog test and the lint rule against direct database access

## 2. Sign-in, roles, tokens

- [ ] 2.1 OIDC code flow with PKCE, session, CSRF header, sign-out; remove shared login and operator token
- [ ] 2.2 Workspace create, list, rename; membership add, change, remove; last-admin guard
- [ ] 2.3 Permission table; test every endpoint against every role
- [ ] 2.4 API tokens: create, list, revoke, expiry, last use, scope check
- [ ] 2.5 Decisions record the acting user
- [ ] 2.6 Extend `verify.sh` with the permission matrix and token tests

## 3. Event log

- [ ] 3.1 `event` table, grants, trigger
- [ ] 3.2 Emit events from sign-in, workspace, membership, token, secret, source, scan, decision and export code paths
- [ ] 3.3 List endpoint for admins; retention job; start-up check on the retention setting
- [ ] 3.4 Extend `verify.sh` with immutability and content scan tests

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
