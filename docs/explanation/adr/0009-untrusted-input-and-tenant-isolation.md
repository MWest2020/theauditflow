---
status: draft
last_reviewed: 2026-12-21
---

# 0009: Customer content and customer-supplied addresses are untrusted; tenants are isolated in the database

Decision status: proposed.

## Context

The product reads documents anyone in the customer's organisation could have written, sends their
text to a model, makes requests to a server address a user typed, and writes cells into spreadsheets
an auditor opens. A consultancy holds several clients in one account.

## Decision

- **Prompt injection.** Document text is data. Controls are in code: closed response schema, only the
  four proposable states, passage ids limited to those sent, quote verification, no tools, no model
  output executed or reused as an instruction. Delimiting and a system instruction are mitigation.
  A planted-instruction document is part of the evaluation set.
- **Server-side request forgery.** Requests to a customer-supplied host pass a guard: https only,
  resolved addresses checked against internal ranges, connection to the checked address, redirects
  re-checked and same-host, size and time caps. A network policy denies internal egress as a second
  layer. While only an operator configures sources (demo), this exposure does not exist.
- **Hostile files.** Size, expansion and entry-count limits; XML with a DTD refused; macros never run;
  extraction in a child process with resource limits and no credentials.
- **Export injection.** Values from documents, file names and notes are written as text cells.
- **Tenant isolation.** `workspace_id` on every tenant row from the first migration. With the platform
  foundation: forced row-level security, an application role that cannot bypass it, a catalog test
  that fails on an unprotected table, and 404 for another tenant's ids.

## Rejected

- **A model-based injection filter as the control.** Probabilistic; useful as a signal at most.
- **Block-list check, then a normal HTTP client.** Resolves twice; rebinding passes.
- **Application-level tenant filters only.** One forgotten condition is a breach.
- **Database per tenant.** Cost and migrations grow with every client of every consultancy.

## Consequences

- An injected document can still waste tokens and push a requirement to `not_assessed`. It cannot
  produce a supported finding without a real quote, and a real quote from the injected text itself is
  visible to the auditor as what it is.
- The guard is the code where a defect harms a third party. It gets the densest tests.
- The demo has one tenant and no row-level security. It must not receive a second tenant.
