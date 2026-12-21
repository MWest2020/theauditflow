---
status: draft
last_reviewed: 2026-12-21
---

# 0011: Dev on the home cluster with synthetic data; production on a managed EU host, not yet chosen

Decision status: proposed.

## Context

A home Kubernetes cluster is available with declarative deployment, PostgreSQL, a key service and an
identity provider. The domain theauditflow.nl is reserved. Customers' policies and procedures are
confidential. NFO-006 requires the EU; NFO-012 sets availability targets.

## Decision

- **Dev:** the home cluster, reachable under theauditflow.nl behind a login. Synthetic documents only.
  No customer document, and none of our own real internal documents, is ever processed there. The
  instance carries a banner saying so, and the configuration's data class is `synthetic`.
- **Production:** a managed Kubernetes and PostgreSQL offering in an EU region. No vendor is chosen
  here. `docs/reference/hosting.md` holds the criteria; the choice is an open question for the owner.
- The availability targets of NFO-012 apply to production only.
- The first customer document requires production, a signed processing agreement and the platform
  foundation. Not earlier.

## Rejected

- **Pilot customers on the home cluster.** No availability, no contractual basis, residential network,
  one operator, storage not encrypted at rest.
- **Choose the production vendor now from memory.** Offerings and terms change; the choice needs
  current facts and a price comparison that does not belong in a public repository.
- **Production from the start.** Cost and operations before there is anything to run.

## Consequences

- Dev and production differ (see hosting page): ingress path, storage encryption, key service,
  identity provider, backups. Each difference is listed so that nothing is tested only in production
  by accident.
- A demonstration to a prospect uses the synthetic set. A prospect's own documents cannot be tried
  before production exists. This limits what a demo can promise.
