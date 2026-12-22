---
status: draft
last_reviewed: 2026-12-22
---

# What we miss for a full SaaS (round of December 2026)

The demo shows the product on sample data: dashboard, analysis and drill-down for ISO/IEC 27001:2022
and ISO 9001:2015, auditor decisions, xlsx export, read-only connectors tested against fake servers.
This page lists what stands between that and a product a paying organisation can use, ranked by what
blocks the first real customer first. One round per iteration; the next round replaces this page.

Effort: **S** up to 2 days, **M** up to 2 weeks, **L** more than 2 weeks, for one engineer with an
agent. "Change" names the OpenSpec change that holds or will hold the work.

## Ranked gaps

| # | Gap | Why it blocks | Effort | Change |
|---|---|---|---|---|
| 1 | **Scan pipeline** (extract with anchors, dedup, claims, landscape, contradictions, triage, preparation) | Everything on screen is still fixed sample answers. Without it there is no product, only a demo of one | L | `add-demo` groups 3 to 5 |
| 2 | **Evaluation against thresholds with a real model** | The value claim (finds the planted contradictions, never calls a gap "conform" without a quote) is unproven until a committed report meets every threshold | M | `add-demo` 5.4, 6.3 |
| 3 | **EU model endpoint without retention** (Bedrock EU or another EU provider, contract: no training, no retention) | Customer documents may only go to such an endpoint (ADR 0003); the current real provider is for synthetic data only | M | `add-demo` 6.1, 6.2 |
| 4 | **Tenants, users and roles**: organisations and workspaces, named users, roles auditor, director (read-only), editor (manages sources and actions), admin; row-level security | One shared login and one workspace today; a second customer cannot be let in | L | `add-platform-foundation` |
| 5 | **Audit trail** of who decided, changed or exported what | Decisions now carry the signed-in e-mail but live in memory; an auditor's record must survive and be exportable | M | `add-platform-foundation` (event log) |
| 6 | **Persistent store** (PostgreSQL, migrations, backups with a tested restore) | Decisions vanish on restart; no scan results can be kept | M | `add-demo` 1.x, `add-platform-foundation` |
| 7 | **Legal**: processing agreement (DPA) template, sub-processor list, privacy statement, terms; norm-text position written down | No customer document can be processed without a DPA. ISO and NEN do not allow copying their text, and ISO's licence excludes AI use and text and data mining of it; the product must stay on clause numbers and our own questions, and say so | M (mostly owner, with a lawyer) | none yet; see [norm packs](norm-packs.md) |
| 8 | **Customer source onboarding**: connect Nextcloud and Drive from the screen, credentials encrypted per workspace, SSRF guard, include and exclude, coverage report | Sources are operator configuration now | L | `add-source-onboarding` |
| 9 | **Google restricted scope**: `drive.readonly` for a public app that stores or transmits the data needs Google's yearly security assessment (CASA) and app verification | Until then: a service account and a folder the customer shares with it. Public "Sign in with Google Drive" waits for CASA | M plus external lead time | `add-source-onboarding` (later phase) |
| 10 | **Data residency and hosting**: EU host chosen, all processing and backups in the EU, sub-processors listed, security page that states retention as it is | Dev runs on the home cluster behind a third party's edge, synthetic data only | M | phase 5, `docs/reference/hosting.md` |
| 11 | **Retention and deletion**: per-workspace retention of quotes and metadata, deletion on request and at contract end, deletion that survives a restore (tombstones), export before deletion | GDPR and customer trust; ADR 0004 already keeps no source files | M | `add-platform-foundation` |
| 12 | **SSO for customers** (OIDC first, SAML and Entra ID later) and scoped API tokens | Larger customers and consultants with many clients expect it | M | `add-platform-foundation`, phase 12 |
| 13 | **Pipeline robustness**: sandboxed extraction of hostile files, size and time limits, backoff per source, resumable jobs, partial results labelled as partial, OCR for scans without a text layer | Real document sets hold broken PDFs, huge spreadsheets and scans | M | `add-source-onboarding` (hardening) |
| 14 | **Onboarding**: first-run path (connect a source, pick standards and scope, start a scan, read the dashboard), empty states, a demo workspace per new account | Self-service sign-up depends on it | M | phase 3 |
| 15 | **Billing hooks**: plans with scan and token limits per workspace, usage metering already per call, a payment provider, invoices | Needed before charging; metering exists in the design | M | phase 11 |
| 16 | **Persistent auditor workflow**: decision per requirement with evidence-changed marker after a rescan, action owners and due dates, interview plan per role with dates (calendar export) | The audit itself happens over days; the tool must hold the state between visits | M | `add-demo` auditor-decisions, FO-019 |
| 17 | **Full norm-pack review**: both packs checked against a licensed copy by a qualified person; ISO 9001:2026 pack and a 2015-to-2026 transition view | Packs are the pack author's reading (reviewer "pending"). ISO 9001:2026 appeared on 16 September 2026; certified organisations move to it by 30 September 2029, which is a concrete reason to buy | M | phase 4 |
| 18 | **SharePoint and OneDrive** (Graph, `Sites.Selected` per site with admin consent) | The closest competitor works inside Microsoft 365; many Dutch SMEs keep their documents there | L | phase 7 |
| 19 | **Acceptance by auditors and certification bodies**: the xlsx and report as working papers; how AI-assisted preparation is presented | No source shows a certification body accepting AI gap analyses as evidence; the product is a finding aid and the evidence is the source document | S for us, owner's conversations | none |
| 20 | **Operations**: monitoring, alerting, status page, incident process, on-call, SLO | Paying customers need to know when it is down | M | phase 5 |
| 21 | **Dutch interface and rationale language** | First customers are Dutch; documents are Dutch already | M | phase 5 |
| 22 | **PDF report with own logo, MCP server, BYOK** | Wanted, not blocking | M each | phases 8, 9 |

## Ranking logic

1 to 3 decide whether there is a product at all. 4 to 7 decide whether a second organisation may
use it with real documents. 8 to 14 decide whether it scales beyond hand-holding. 15 onwards decide
whether it is a business.

## What the market says (December 2026 scan)

- Large GRC platforms collect evidence through integrations with cloud, identity and HR systems, and
  aim at software companies; ISO 9001 is at most an add-on there.
- The closest competitor is a Dutch tool that works inside Microsoft 365 and SharePoint, keeps
  documents with the customer, runs its AI in an EU Azure region and covers both standards.
- Where this product is different: **no migration and several sources at once, Nextcloud and Google
  Drive first**; **every statement tied to a literal, checkable quote with its location**; **an
  auditor and a director view of the same audit**; ISO 9001 and 27001 together, with the 9001:2026
  transition as a reason to act now.
- Not a differentiator: templates and policy generation, "hosted in the EU" (everyone claims it),
  xlsx export, the lowest price.

The full scan, with sources and pricing hypotheses, is kept outside this public repository.

## Questions this round raises for the owner

1. Name the first pilot customer or auditor; items 4 to 7 should be sized to them.
2. Which EU model endpoint and contract (item 3)?
3. Who reviews the norm packs against a licensed copy, and does the licence allow that use (item 17)?
4. Google: stay with a customer-shared folder and a service account until CASA is worth it (item 9)?
