---
status: draft
last_reviewed: 2026-12-30
---

# Coverage of the requirements

Every id of [requirements](requirements.md), where it lands, and whether it is built as asked.
"Lands in" names a change under `openspec/changes/` or a phase of [roadmap.yml](roadmap.yml).
Reasons refer to the ADRs under `docs/explanation/adr/`.

The sheet marks 28 of 32 functional requirements as MVP. That is a product, not a minimum. The first
three changes cover what proves the idea and what must be true before a customer document enters;
the rest is ordered behind them.

## Functional

| Id | Lands in | As asked? |
|---|---|---|
| FO-001 | add-demo (operator-configured); add-source-onboarding (self-service) | Changed because no read-only scope exists for Nextcloud app passwords: read-only rests on a dedicated account with read-only shares and a client limited to `PROPFIND` and `GET` (ADR 0008). "No limit on sources" means no technical cap; plan limits are phase-11 |
| FO-002 | phase-7 | Changed because it follows Nextcloud and Drive; not in the first version |
| FO-003 | add-demo (service account, one shared folder); add-source-onboarding (OAuth, Testing status); phase-7 (public use) | Changed because `drive.readonly` is a restricted scope that needs verification and a recurring security assessment before public use (ADR 0008) |
| FO-004 | add-demo (local folder only); add-source-onboarding (upload) | Changed because upload needs the encrypted spool and sandbox first (ADR 0004); ODT and ODS are added |
| FO-005 | add-source-onboarding | As asked. The demo reads one configured root per source |
| FO-006 | add-demo | Changed because author is filled only when the source provides it; never guessed |
| FO-007 | add-demo | As asked |
| FO-008 | add-demo | Changed because documents are grouped by the topics of their verified claims, from a configured list, instead of free clustering |
| FO-009 | add-demo | As asked, with one limit: a statement without a verified quote behind it is dropped |
| FO-010 | add-demo | As asked, with two limits: a contradiction is shown only with a verified quote from each of two documents, and differences between versions of one document are shown as version differences |
| FO-011 | phase-6 | As asked (sheet: V2). Groundwork in add-demo: hashes, revision markers, results keyed by content hash |
| FO-012 | add-demo (15 requirements of ISO/IEC 27001:2022); phase-4 (full 27001:2022, ISO 9001:2015); phase-12 (14001, NEN, VCA) | Changed because standard text cannot be used: packs hold clause numbers and our own questions (ADR 0007), and writing them is domain work per standard |
| FO-013 | phase-12 | As asked (sheet: V2). Open point: an imported checklist containing licensed text would reach the model |
| FO-014 | add-demo | Changed because four states are not enough: `not_applicable` (auditor only) and `not_assessed` are added, and absence of documents alone gives `unclear_interview` (ADR 0006) |
| FO-015 | add-demo | Changed because the quote is verified by code and shown from the source text (ADR 0005); the anchor is a page for PDF, a heading path for DOCX, sheet and rows for XLSX |
| FO-016 | add-demo; add-platform-foundation (named author) | As asked. Decisions are append-only and name the signed-in user; auditors confirm or dispute them (built 2026-12-22) |
| FO-017 | add-demo | As asked. Priority is set by rule, not by the model, and shows its reason |
| FO-018 | add-demo | As asked. Available to everyone until plans exist (phase-11) |
| FO-019 | phase-12 | As asked (sheet: V2, Could). Candidate to drop |
| FO-020 | add-demo (xlsx); phase-8 (csv) | Changed because xlsx comes first; it includes the landscape, actions and interview questions |
| FO-021 | phase-8 | Changed because it is not needed to prove the idea |
| FO-022 | phase-9 | Changed because the sheet has it as MVP. A key for a non-EU endpoint needs explicit admin acceptance (ADR 0003). The provider port exists from add-demo |
| FO-023 | add-demo (token budget and usage per scan); add-ingest-first (cost per call and scan at list price from `models/prices.yaml`, the instance's monthly cap on billed calls); phase-9 (dashboard); phase-11 (monthly limit per plan) | Changed because it is split. Usage is shown in tokens and, for billed providers, in USD at list price per scan; the instance's monthly total is for the operator only, because it spans workspaces |
| FO-024 | add-platform-foundation | Changed because isolation is built for everyone; limiting it to plans is phase-11. Several workspaces per user with forced row-level security are built (2026-12-22) |
| FO-025 | add-source-onboarding | Changed because there is no separate wizard: the empty state of the main screen leads through connect, folders, first scan |
| FO-026 | add-platform-foundation (four roles: owner, consultant, auditor, viewer; OIDC); phase-12 (SAML, Entra ID) | Changed because roles and OIDC are needed from the first customer; only SAML waits. Roles and OIDC token verification are built (2026-12-22) |
| FO-027 | add-demo onwards | As asked. Every change adds its endpoints to the same OpenAPI 3.1 document |
| FO-028 | phase-9 | Changed because the sheet has it as MVP. Read-only first, on the same API |
| FO-029 | phase-10 | Changed because it is later, and the sheet says .com while the reserved domain is theauditflow.nl. The security page must state retention as ADR 0004 words it |
| FO-030 | add-demo | As asked |
| FO-031 | phase-10 | Changed because it is later. Statements about other products need the owner's review |
| FO-032 | phase-10 | As asked |

## Non-functional

| Id | Lands in | As asked? |
|---|---|---|
| NFO-001 | add-demo; add-source-onboarding; phase-7 (Graph) | Changed because "read-only scopes" is true for Google and Microsoft and not for Nextcloud (ADR 0008). In addition no connector has a write operation at all |
| NFO-002 | add-platform-foundation; phase-5 | Changed because it is made precise: TLS 1.3 at external endpoints and TLS to database and key service in production; AES-256-GCM envelope encryption for secrets; storage encryption is a hosting criterion. Dev differs (see hosting) |
| NFO-003 | add-platform-foundation; phase-9 (model keys) | Changed because the store is a KMS port with OpenBao transit in dev, not a platform-specific secret store (ADR 0010, ADR 0001) |
| NFO-004 | add-demo (no file bytes stored); add-source-onboarding (spool, re-fetch on retry); phase-5 (zero-retention mode) | Changed because it is made honest: source files are never stored in any mode; the option additionally deletes extracted text; quotes, metadata and hashes are always kept (ADR 0004) |
| NFO-005 | add-platform-foundation | Changed because it applies to all plans: the log is needed for our own accountability, and it is cheap. Built: append-only, readable by owners and auditors, retention with a 365-day floor in the database (2026-12-22) |
| NFO-006 | add-demo (data class restricts provider and region); phase-5 (production host) | Changed because the Cloudflare region is replaced by a managed EU host (ADR 0001, 0011) and the model endpoint must be in the EU (ADR 0003). BYOK can leave the EU by explicit acceptance |
| NFO-007 | phase-5 (processing agreement before the first customer document); phase-10 (security page) | Changed because the agreement is needed earlier than the website. The legal text is the owner's |
| NFO-008 | add-demo (one image, no platform services); phase-12 (supported offering) | Changed because the technical part is pulled forward: one runtime everywhere (ADR 0001) |
| NFO-009 | add-demo; phase-8 (e-mail) | Changed because the queue is PostgreSQL, not a platform queue (ADR 0002) |
| NFO-010 | add-demo (basic retry); add-source-onboarding (jitter, budget, concurrency); phase-7 (Graph) | As asked |
| NFO-011 | add-demo | As asked. Passages follow document structure; a cut-off candidate set is shown |
| NFO-012 | phase-5 (99.5% target); phase-12 (99.9% commitment) | Changed because it applies to production only and not to Cloudflare infrastructure (ADR 0011) |
| NFO-013 | phase-5; add-platform-foundation (tombstones, restore procedure) | Changed because backups also hold quotes and extracted text, and keep deleted data until they expire; a restore replays deletions (ADR 0004) |
| NFO-014 | phase-5 | Changed because the demo is English only. Strings are in one catalog from the start; packs get both languages in phase-4 |
| NFO-015 | add-demo | As asked, for the one screen |
| NFO-016 | add-demo | As asked |
| NFO-017 | phase-12 | As asked (Could). Our own real documents may be processed only on production, never on dev |
| NFO-018 | add-demo | Changed because no CLI is planned; the generated client and HTTP serve scripts (ADR 0002) |
| NFO-019 | add-demo | Changed because "three clicks" is measured on a named list of core actions |
| NFO-020 | add-platform-foundation | As asked. OIDC sign-in with verified tokens is built; the operator token is removed; scoped API tokens are open |
| NFO-021 | phase-10 | As asked. Cloudflare Pages is acceptable for the static site (ADR 0001) |

## Requirements the sheet does not have

Added by the specs, each marked "no id" or "no NFO covers" where it appears:

- Prompt injection from document text; hostile files; export formula injection (ADR 0009).
- Server-side request forgery through a customer-supplied address (ADR 0009).
- Proof of tenant isolation by test, not only its existence.
- Quote verification and the handling of unverifiable output (ADR 0005).
- An evaluation set with thresholds for triage and contradiction quality.
- Licensing of standard texts (ADR 0007).
- Deletion on request, and its interaction with backups (ADR 0004).
- A coverage report of what was seen, read and skipped.
- A production environment and a pilot as an explicit phase.

## Contradictions inside the sheet

- NFO-008 (self-hosted container) against NFO-003, NFO-009, NFO-012 (Cloudflare platform services).
- NFO-004 (only metadata and results kept) against FO-015 (quotes) and FO-011 (compare with last scan).
- NFO-013 (30-day backups) against deletion on request under NFO-007.
- NFO-001 (read-only scopes for all connectors) against what Nextcloud offers.
- NFO-006 (everything in the EU) against FO-022 (customer keys for providers without EU processing).
- FO-012 (built-in ISO, NEN, VCA) against the publishers' licence terms.
- FO-024, FO-028 (Pro and Enterprise) and FO-026 (Enterprise, V2) against NFO-020 (all plans): tokens
  and scopes for everyone need workspaces and roles for everyone.
- NFO-005 (Enterprise) against FO-016 and NFO-007: an accountable audit tool needs the log on every plan.
- FO-029 (.com) against the reserved domain.
- NFO-018 (CLI as thin client) with no functional requirement for a CLI.
