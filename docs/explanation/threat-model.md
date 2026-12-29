---
status: draft
last_reviewed: 2026-12-29
---

# Threat model

Scope: the application as designed in `openspec/changes/`. Method: per asset, who could harm it, how,
what stops it, and what remains. "Demo", "foundation" and "onboarding" name the change that brings a
control. A control without a change is not there yet.

## Assets

1. Customer document content: extracted text, claims, quotes.
2. Customer credentials: Nextcloud app passwords, Google refresh tokens, later model keys.
3. The customer's source systems (must not be changed).
4. Findings and auditor decisions (must be attributable and unaltered).
5. Other parties' internal networks reachable from our worker.
6. The model budget.

## Actors

- An outsider on the internet.
- A user of workspace A aiming at workspace B.
- An author of a document in the customer's organisation, with no account here.
- A workspace admin who enters a hostile server address.
- A compromised dependency or container.
- The operator, by mistake.

## Threats and controls

| # | Threat | Control | Arrives with | Residual |
|---|---|---|---|---|
| T1 | Document text instructs the model to change a result (prompt injection) | Closed response schema; four proposable states; passage ids limited to those sent; quote verification; no tools; planted document in the evaluation set | Demo | Wasted tokens; a requirement pushed to `not_assessed`; a real quote from hostile text shown as a quote, which the auditor can see for what it is |
| T2 | Model invents a quote or a source | Literal match in the cited passage; source slice shown; unverified means not shown as supported | Demo | A real but irrelevant quote; auditor review and evaluation |
| T3 | Admin points a connector at an internal address, directly, by redirect or by DNS rebinding | Outbound guard; network policy denying internal egress | Onboarding | A guard defect; mitigated by the second layer. In the demo no user can supply an address |
| T4 | Hostile file: decompression bomb, XML entity expansion, parser exploit, macro | Size, expansion and entry limits; DTD refused; macros never run; child process with resource limits and no credentials | Limits in demo; sandbox in onboarding | A parser exploit inside the child can read that file's bytes and the process memory; it holds no credentials. Network isolation of the child is not planned |
| T5 | Formula or link injection through an export | Document-derived values written as text cells | Demo | CSV, when added, needs the same rule |
| T6 | Cross-tenant read or write | `workspace_id` everywhere; forced row-level security; non-owner application role (T20); catalog test; 404 for foreign ids | Column in demo; enforcement in foundation | The one definer function; reviewed and unique. The demo has a single tenant and must keep it |
| T7 | Stolen session or token | `HttpOnly`, `Secure`, `SameSite` cookie; CSRF header; hashed tokens with expiry, scopes and immediate revocation | Foundation | Token theft from a user's script host. The demo's shared password has none of this. Since 2026-12-22 the demo refuses a browser write whose `Origin` is not `BASE_URL` (in place of the CSRF header until the foundation) |
| T8 | Credential disclosure from the database, logs or backups | Envelope encryption with the key in a key service; write-only API; redaction and log scan tests | Foundation | Compromise of worker memory during use. In the demo credentials are cluster Secrets with read-only reach to synthetic data |
| T9 | The product changes or deletes customer files | No write operation; verb allow-list; read-only scopes where the provider has them; dedicated account and permission warning for Nextcloud | Demo | A Nextcloud credential that could write exists if the customer set it up so; theft of it is T8 |
| T10 | Altered or disowned decisions | Insert-only decisions with actor and time; append-only event log | Decisions in demo; actor and log in foundation | Database owner access. The demo records the signed-in e-mail behind the login proxy (`demo` with the shared password) and keeps the rows in memory only, so they are lost on restart |
| T11 | Document text leaves the EU or is retained by a provider | Data class restricts provider, region and model; no file bytes stored; quotes capped | Demo | BYOK with a non-EU endpoint, by explicit admin acceptance (later phase) |
| T12 | Standard text enters the repository or a prompt | Pack schema, length caps, named reviewer | Demo | Copied sentences that a lint cannot detect |
| T13 | Runaway cost: huge corpus, retry loop, injected text inflating output | Token estimate and budget per scan; output caps; one retry; one active scan per workspace | Demo | No per-workspace monthly limit until billing |
| T14 | Deleted data returns after a restore | Tombstones outside the database, replayed before traffic | Foundation | Data persists in backups until they expire; stated to the customer |
| T15 | Supply chain: malicious package or base image | Locked dependencies; digest-pinned images; non-root, read-only filesystem; default-deny network | Demo | No signature verification or SBOM yet |
| T16 | Abuse of public endpoints: password guessing, floods | Login delay in the demo; OIDC provider's protections later | Demo, foundation | No application rate limit per token; to be added before production |
| T17 | Third-party edge sees dev traffic in clear | Dev holds synthetic data only | Demo | Not acceptable for production; see hosting |
| T19 | An owner uploads a logo that carries script or tracking (SVG with `script`, event handlers, external `href` or `url()`, entity expansion), or a polyglot image | PNG and JPEG by signature only; SVG with a DOCTYPE refused, then rebuilt from an element and attribute allowlist without external references; 200 KB cap in the API and the database; served with `Content-Security-Policy: default-src 'none'; sandbox` and `nosniff`; shown through `<img>`, where scripts never run | Overview and style | A construct the allowlist lets through that a browser renders surprisingly; it still cannot run or load anything |
| T20 | The application's database role switches row-level security off (a bug or an injection that reaches DDL) | Migrations run as a separate role that owns the schema (`MIGRATION_DATABASE_URL`); the application role has row access only, so it cannot disable or un-force RLS, drop a policy or a trigger (`tests/test_db_roles.py`) | Foundation | The migration role's secret is mounted in the init container only |
| T21 | Personal data in document text and file names (names, e-mail, phone, IBAN, BSN, addresses) reaches the model provider, which does not need it | T11 (EU endpoint, no provider-side retention); with the owner's masking setting on: passages, labels, names and own-standard text masked before every model call (dictionary, validated patterns, our own recogniser instance), a residual guard at the provider port that no fallback catches, a scan that stops before any call when masking cannot run (ADR 0014) | Yes, with masking on (built 26 December 2026; off by default, the owner's choice). Leak rate: [evaluation](../reference/eval-2026-12-26-pseudonymisation.md); round trip through the API: [29 December](../reference/eval-2026-12-29-masking-roundtrip.md) | With masking off: all of it. With masking on: identifiers the recogniser misses, at the measured leak rate, and indirect identifiers (job titles, small teams), which masking does not remove |
| T22 | A document plants placeholder-shaped text so that restoring model output puts a real value where it does not belong | Placeholder-shaped source text of a known type masked as `PLACEHOLDER_LIKE` first; restoration only from the placeholders of the request that produced the text (also when the model drops a bracket, on an exact type and code match only); anything else placeholder-shaped shown as "[unknown reference]" and counted (ADR 0014) | Yes (tests in `tests/test_masking.py`) | A confusing rationale; quotes are unaffected, they are original slices |
| T18 | Operator uses the dev instance for real documents | Banner; data class `synthetic`; listed users | Demo, foundation | Discipline. The system cannot tell synthetic from real |

## Not yet addressed

- Personal data reaching the model provider (T21): built in ADR 0014 as the owner's per-workspace choice, off by default; with it off, T11 is the only control.
- Rate limiting per token and per workspace.
- Signed images and a software bill of materials.
- Network isolation of the extraction child process.
- Malware scanning of uploads (the product never executes or redistributes files, so the risk is to
  the parser, covered by T4).
- A process for vulnerability reports.
- An independent penetration test before production.

## Reviewing this page

Each change that adds a row's control updates the row. A threat is closed only when its test is in
`verify.sh`.
