---
status: draft
last_reviewed: 2026-12-22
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

## What runs there (scan mode)

- `migrate` (init container of the API): migrations and the demo workspace and audit.
- `api`: the screen and `/v1`, `DATA_MODE=scan`. It reads the latest finished scan from PostgreSQL.
- `worker`: one replica; claims scan jobs, reads the sources, extracts, runs the analysis.
- PostgreSQL: a database and role `lantri` on the cluster's CloudNativePG cluster; the connection
  string comes from a Secret created out of band.
- Sources: the in-cluster Nextcloud with the synthetic Nextcloud half (read-only share,
  `NEXTCLOUD_ALLOW_CLUSTER_HTTP=true` because it is reached over the pod network), and the Drive
  half from the image as a folder source until a Google service account exists.

**No model is called in the cluster.** `LLM_PROVIDER=fake`: the model's part of the pipeline
replays the hand-written answers of the synthetic set; reading, extraction, quote verification,
triage rules, priorities and storage run for real. `claude_cli` refuses to start inside the image,
and the subscription it uses is for the operator's own development only. Model results come from
the operator's machine: the evaluation report (`docs/reference/eval-*.md`) shows what a real model
does on the same set. Showing a model's results in the cluster needs an API key or Bedrock
(add-demo tasks 6.1 and 6.2).

## Still to do (task 8.4)

The owner's steps for the full demo: Google service account and shared folder, provider key.
