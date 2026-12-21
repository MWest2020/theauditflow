---
status: draft
last_reviewed: 2026-12-21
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

## Login

`AUTH_MODE=forwarded_user`: the cluster's login proxy (OIDC against the cluster's Keycloak) signs
people in and passes their e-mail address. `ALLOWED_USERS` narrows it to named addresses. A
NetworkPolicy lets only the proxy reach the API. See [configuration](../reference/configuration.md).

## Still to do (task 8.4)

The owner's steps for the full demo: Google service account and shared folder, Nextcloud account
and read-only share, provider key, database role. See [start here](start-here.md).
