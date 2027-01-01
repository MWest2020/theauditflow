---
status: draft
last_reviewed: 2027-01-01
---

# Deploy to dev (the home cluster)

The dev preview runs on the owner's home cluster, synthetic data only, behind a login. Its
manifests live in the homelab GitOps repository (the cluster's own pattern), not here; this
repository's `deploy/base` holds the generic manifests a later environment builds on. The exact
hostname and the cluster runbook are in that repository.

## How a build gets there

1. `verify.sh` passes on `main` (CI).
2. An image `ghcr.io/mwest2020/theauditflow:sha-<commit>` is published. Until the image job in
   `deploy/ci/verify.yml` is moved into `.github/workflows/` by someone allowed to change workflow
   files, `uv run python scripts/publish_image_stopgap.py` publishes the same image from a clean
   checkout and prints its digest-pinned reference.
3. That reference goes into the homelab manifests in a pull request; Argo CD rolls it out.

## Login, roles and workspaces

`AUTH_MODE=oidc`: the cluster's login proxy (oauth2-proxy, Keycloak realm, code flow with PKCE)
signs people in and passes the ID token as `Authorization: Bearer`. The API verifies the token
against the realm's keys (`OIDC_JWKS_URL`, fetched in-cluster from Keycloak's edge proxy; the
`iss` stays the public name) and reads the user from it. `ALLOWED_USERS` is the dev user list.
`DEMO_WORKSPACE_OWNERS` makes named addresses owners of the demo workspace at their first sign-in;
they add consultants, auditors and viewers by e-mail. A NetworkPolicy still lets only the proxy reach
the API, as a second wall. Keycloak's ID tokens live five minutes, so the proxy refreshes the session
every four (`--cookie-refresh=4m`). See [configuration](../reference/configuration.md) and the
[API page](../reference/api.md) for the roles.

The database role must not be a superuser and must not have `BYPASSRLS`; the cluster's managed role
is neither.

## What runs there (scan mode)

- `migrate` (init container of the API): migrations and the demo workspace and audit, as the
  migration role (`MIGRATION_DATABASE_URL`, mounted in this container only); the application role in
  `DATABASE_URL` keeps row access only.
- `api`: the screen and `/v1`, `DATA_MODE=scan`. It reads the latest finished scan from PostgreSQL.
- `worker`: one replica; claims scan jobs, reads the sources, extracts, runs the analysis.
- PostgreSQL: a database and role `lantri` on the cluster's CloudNativePG cluster; the connection
  string comes from a Secret created out of band.
- Sources: the in-cluster Nextcloud with the synthetic Nextcloud half (read-only share,
  `NEXTCLOUD_ALLOW_CLUSTER_HTTP=true` because it is reached over the pod network), and the Drive
  half from a Google Drive folder shared with a service account as Viewer (homelab #154; before, a
  folder source from the image). On this
  synthetic-data instance every new workspace gets the same operator sources.
- The worker also runs the audit-log retention job once an hour.

**Model calls** (since 30 December 2026): `LLM_PROVIDER=anthropic`, profile `economy`, on synthetic data
only, with the API key as a Kubernetes Secret in the worker and a monthly cap below the API credit
(`LLM_MONTHLY_BUDGET_USD`). An ingest calls no model. Back to no model is `LLM_PROVIDER=fake`: the
model's part then replays the hand-written answers of the synthetic set. `claude_cli` refuses to start
inside the image. See [models and tokens](../reference/models-and-tokens.md).

**Masking**: our own recogniser instance (`lantri-recogniser`) runs next to the worker, so an owner can
switch masking on ([masking](../reference/masking.md)).

## Google Drive (task 8.4)

The Drive source reads through a service account: the manifests mount an optional Secret with the key
file (`lantri-drive`), and homelab #154 flipped the source from the bundled folder to Drive. The steps,
with literal values, are in the homelab runbook (`docusaurus/docs/runbooks/lantri.md`, section
"Google Drive"). After the flip, `theauditflow preflight --expect` in the worker must report
every expected file of both halves and nothing else.

Still to do: the `bedrock` provider in an EU region, before any customer document (add-demo 6.2).
