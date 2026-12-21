---
status: draft
last_reviewed: 2026-12-21
---

# 0001: Containers on Kubernetes, not edge functions

Decision status: proposed. The owner has not confirmed it.

## Context

The requirements sheet assumes Cloudflare Workers in three places (NFO-003, NFO-009, NFO-012). NFO-008
asks for a self-hosted option as a container. Development runs on a home Kubernetes cluster. The work
is long-running: fetching and parsing large files, many model calls per scan.

## Decision

The application is a container image that runs on Kubernetes in dev, in production and at a customer.
One image, three entrypoints (api, worker, migrate). Cloudflare may serve the static public website
and DNS. It does not sit in front of, or run, the application in production.

## Rejected

- **Workers for everything.** CPU and memory limits do not fit document parsing; the queue, secrets
  and database would be platform products with no self-hosted equivalent, so NFO-008 would need a
  second implementation.
- **Workers for the API, containers for the worker.** Two runtimes, two deployment paths, two places
  for tenant isolation to go wrong.
- **Virtual machines with a process manager.** Works, but dev already has declarative deployment and
  a customer cluster would not accept it.

## Consequences

- NFO-003, NFO-009 and NFO-012 are met by other means than the sheet names: a KMS port, a PostgreSQL
  queue, and the production host's availability.
- A production cluster must be chosen and operated (ADR 0011).
- The dev instance is reached through a third-party tunnel. That is a dev-only arrangement.
