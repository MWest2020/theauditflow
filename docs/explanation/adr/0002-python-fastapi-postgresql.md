---
status: draft
last_reviewed: 2026-12-21
---

# 0002: Python, FastAPI and PostgreSQL as the only datastore

Decision status: proposed.

## Context

One maintainer. Document parsing libraries and model SDKs are strongest in Python. The API must be
described in OpenAPI 3.1 (FO-027) and every client must be thin (NFO-018).

## Decision

- Python 3.12+ managed with uv. FastAPI, which emits OpenAPI 3.1.
- PostgreSQL is the only datastore: relational data, full-text search, the job queue (`FOR UPDATE SKIP
  LOCKED`), sessions, and the short-lived upload spool.
- One worker process type in the same image.
- Web UI: TypeScript against a client generated from the OpenAPI document. No framework in the demo.
- Public website: static Astro, separate from the application.

## Rejected

- **Redis or a message broker for jobs.** A second stateful service to host in the EU, back up and
  secure, for a load one database handles.
- **Object storage for files.** Source files are not kept (ADR 0004); the only file-shaped need is a
  24-hour upload spool.
- **A vector database.** Retrieval starts with what the pipeline already knows (structure, full-text
  search). If measurement shows it is too coarse, that is a later decision with numbers.
- **Server-rendered UI.** Puts logic in a second place, against NFO-018.
- **A CLI as a third client.** The generated client and plain HTTP cover scripts; a CLI is not planned.

## Detail that differs from a naive reading

The upload spool is an `UNLOGGED` table with per-file encryption. Unlogged tables are not written to
the write-ahead log and are left out of base backups, so spooled files do not reach the 30-day
backups. The price: a failover empties the spool and the user uploads again. A restore test proves
the property instead of assuming it.

## Consequences

- Throughput is bounded by one database. The queue sits behind an interface.
- CPU-bound extraction runs in child processes; model calls run concurrently in the worker.
