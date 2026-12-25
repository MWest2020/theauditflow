---
status: draft
last_reviewed: 2026-12-25
---

# Architecture

Nothing is built yet. This page describes the design that the changes under `openspec/changes/`
implement. Decisions and their rejected alternatives are in [adr/](adr/0001-containers-on-kubernetes.md).

## In one paragraph

One container image runs as API and as worker. The API is the only place with logic; the screen,
scripts and later an MCP server are clients of the same OpenAPI 3.1 contract. The worker reads
sources through connectors that cannot write, extracts text into passages with anchors, groups
duplicates, extracts claims and compares them for contradictions, and tests the documents against a
norm pack. Every quote is checked by code against the extracted text. PostgreSQL holds everything
that is kept, including the job queue. Source files are not kept.

```mermaid
flowchart LR
  subgraph clients[Clients]
    UI[Web screen]
    SC[Scripts and agents]
  end
  subgraph app[One image]
    API[API<br/>FastAPI, OpenAPI 3.1]
    W[Worker]
  end
  subgraph src[Sources, read-only]
    GD[Google Drive]
    NC[Nextcloud WebDAV]
    UP[Folder or upload]
  end
  PG[(PostgreSQL<br/>data, queue, full-text)]
  LLM[LLM provider port<br/>Bedrock EU / Anthropic API for synthetic data / fake]
  KMS[Key service<br/>via KMS port]
  IDP[OIDC issuer]

  UI --> API
  SC --> API
  API --> PG
  API -. sign-in .-> IDP
  W --> PG
  W -- "client factory:<br/>verb allow-list, outbound guard" --> GD
  W --> NC
  W --> UP
  W -- "passages, our questions" --> LLM
  API -. wrap .-> KMS
  W -. unwrap .-> KMS
```

Dotted lines arrive with `add-platform-foundation`; the outbound guard with `add-source-onboarding`.

## Scan pipeline

| Step | Input | Output | Model call |
|---|---|---|---|
| sync | connector `check` and `list` | documents with metadata, counts | no |
| extract | file bytes, in memory | passages with anchors, hashes; bytes dropped | no |
| dedup | hashes, passage text | exact groups, near groups, primary, differences | no |
| claims | passages of each primary document | claims with verified quotes | one per document |
| landscape | claims per topic | one to five statements, each tied to claims | one per topic |
| contradictions | claims per topic, and the claims that fit no topic as one more group | pairs with two verified quotes | one per topic, plus one for "other subjects" |
| triage | requirement, candidate passages | proposal with verified quotes or absence basis; priority by rule | one per requirement |
| prepare | open requirement, its quotes | action text, interview questions per role | one per open requirement |

Results are keyed by content hash and prompt version: a retry resumes, and an unchanged document costs
nothing on the next scan.

## What is kept and what is not

| Kept in PostgreSQL | Not kept |
|---|---|
| Document metadata and hashes | Source file bytes (never written; uploads wait at most 24 hours in an encrypted spool outside backups) |
| Extracted text (deleted at scan end in zero-retention mode) | Model requests and raw responses; only usage figures and the parsed result are stored |
| Claims, quotes, findings, decisions, notes | Secrets in plaintext |
| Usage per model call | |

## Boundaries that code enforces

| Boundary | Mechanism | Test |
|---|---|---|
| Connectors cannot write | No write operation in the contract; client refuses verbs outside the allow-list | Recorded requests of the whole suite |
| Quotes are real | Literal match after normalisation in the cited passage; source slice is shown | Every stored quote equals its slice |
| AI does not decide | Separate insert-only decisions; effective state shows origin | Re-run leaves decisions untouched |
| Tenants are separate | `workspace_id` everywhere; forced row-level security (foundation) | Catalog test; cross-workspace API tests |
| Customer data stays in the EU | Data class in configuration restricts provider, region and model | Start-up refuses other combinations |
| No standard text | Pack schema without a text field, length caps, named reviewer | Pack lint |
| UI holds no logic | Screen calls only the generated client | Source check; same numbers by script |

## Code layout

`src/theauditflow/` with `api`, `worker`, `connectors`, `extract`, `analysis`, `llm`, `packs`,
`export`, `db`; `web/` for the screen; `normpacks/`; `eval/` for the synthetic set; `deploy/` for
kustomize manifests; `openapi/` for the committed contract.

## Known limits

- A contradiction is found only when both statements were extracted as claims under the same topic.
- Quote verification proves presence, not relevance.
- No OCR: scanned documents are reported as unreadable.
- Nextcloud read-only depends on how the customer sets up the account ([ADR 0008](adr/0008-read-only-connectors.md)).
- Quality on a full standard is unmeasured until the full packs and a larger evaluation set exist.
