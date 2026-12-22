---
status: draft
last_reviewed: 2026-12-22
---

# Hosting

Two environments. The same image runs in both ([ADR 0001](../explanation/adr/0001-containers-on-kubernetes.md),
[ADR 0011](../explanation/adr/0011-environments-dev-and-production.md)).

## Dev: the home cluster

Synthetic data only, behind a login. Under theauditflow.nl once that zone is moved; until then a
preview subdomain of a domain the owner already runs ([deploy to dev](../how-to/deploy-dev.md)).

| Part | In dev |
|---|---|
| Deployment | Kustomize manifests in `deploy/dev`, synced by the cluster's ArgoCD |
| Workloads | `api` and `worker`, one replica each; migrations as init container |
| Database | A database and role on the cluster's shared CloudNativePG PostgreSQL |
| Backups | The shared cluster's scheduled backups |
| Identity | The cluster's login proxy against its Keycloak does the OIDC flow; the API verifies the ID token itself (`AUTH_MODE=oidc`) and enforces four roles per workspace |
| Key service | The cluster's OpenBao, transit engine, from the platform foundation |
| Ingress | The cluster's tunnel pattern; a third party terminates TLS at its edge |
| Credentials | Kubernetes Secrets created out of band; none in git |
| Model endpoint | Claude Code in a worker on the operator's machine, or Anthropic API or Bedrock EU, by configuration; data class `synthetic` |

Owner steps before first deployment are listed in the demo's how-to (task 8.4 of `add-demo`).

## Production: criteria, no choice yet

Open question for the owner: which provider. Compare current offerings on these criteria; do not
choose from memory.

Must have:

1. Legal entity and data centres in the EU; a processing agreement; a published sub-processor list.
   State whether a non-EU parent company is acceptable, since that decides which offerings qualify.
2. Managed Kubernetes with network policy enforcement, or an equivalent that runs the unchanged image.
3. Managed PostgreSQL with point-in-time recovery, encrypted storage, TLS, and control over backup
   retention (30 days) and region. Row-level security and unlogged tables must be available.
4. A key service that offers wrap and unwrap with keys that cannot be exported, or room to run OpenBao
   with a proper unseal mechanism.
5. Volume and backup encryption at rest with AES-256.
6. Ingress where TLS 1.3 terminates on infrastructure covered by the same agreement.
7. Private connectivity or fixed egress addresses, so customers can allow-list the product at their
   Nextcloud.
8. Access to an EU model endpoint that meets [ADR 0003](../explanation/adr/0003-llm-provider-port-eu-default.md);
   today that means an account at the cloud that offers it, whatever hosts the cluster.
9. An availability commitment compatible with NFO-012 for the managed parts.

Should have: certification relevant to customers (ISO/IEC 27001 at least), audit logs of platform
access, a second zone, an exit path (standard Kubernetes and PostgreSQL, no proprietary services in
the data path).

Also to decide: the identity provider for production, where e-mail is sent from, where the container
registry lives, and who is on call.

## What differs between dev and production

| Topic | Dev | Production |
|---|---|---|
| Data | Synthetic only | Customer documents |
| Tenants | One in the demo | Many, with row-level security |
| Ingress | Third-party tunnel and edge | TLS 1.3 on contracted infrastructure, no third-party edge in the request path |
| Hops inside the cluster | May be plain HTTP | TLS to the database and key service required by configuration |
| Storage at rest | Not encrypted | Encrypted |
| Key service | Single node, lab unseal | Managed or properly unsealed, backed up |
| Availability | None promised | NFO-012 targets |
| Backups | Shared cluster schedule | Daily, encrypted, 30 days, restore tested, tombstone replay |
| Model endpoint | Any, synthetic data class | EU region, no provider-side retention |
| Egress | Named hosts | Public internet through the outbound guard; internal ranges denied |
| Operators | One | To be decided |

Anything in the right column that the dev cluster cannot reproduce is tested in production before the
first customer, and listed in the pilot phase of the roadmap.

## Cost drivers

No amounts here; they change and do not belong in this repository.

- **Model tokens** dominate variable cost. Per scan roughly: corpus size once (claims), plus per
  requirement the candidate passages (triage), plus claims per topic (comparison). Levers: content-hash
  caching of unchanged documents, the candidate limit, the token budget, the model chosen per role.
- **EU endpoint premium** and the absence of a batch interface there: no batch discount.
- **Managed PostgreSQL**, sized by extracted text and coverage rows, with point-in-time recovery storage.
- **Kubernetes control plane and nodes**: two small workloads; memory is set by the largest file parsed.
- **Key service**: per-request or per-instance, depending on the provider.
- **Egress**: fetched files come in, little goes out.
- **Google verification and the recurring security assessment** for the restricted Drive scope.
- **Operations time**: upgrades, restores, on-call. On a one-person team this is the largest real cost.

Self-hosted at a customer: they carry infrastructure and model cost; we carry support and upgrade cost.
