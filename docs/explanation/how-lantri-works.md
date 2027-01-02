---
status: current
last_reviewed: 2027-01-02
---

# How it works, end to end

The product reads the policies and procedures an organisation already has, where they already live,
and prepares an audit from them: what the documents say, where they contradict each other, how they
stand against each requirement of a standard, and what to do or ask before the auditor comes. The
name on the screen comes from `DISPLAY_NAME` ([configuration](../reference/configuration.md)); on the
dev preview it is Lantri.

For the steps on screen, see [your first scan](../how-to/first-scan.md); for every screen and button,
[screens](../reference/screens.md).

## Short answers

- **Is a scan the landscaping?** No. A scan is the whole run. Its first part, the ingest, reads and
  sorts the files and needs no model. The landscape (what the documents say per topic, and where they
  contradict) is made in the model step, like the triage and the preparation.
- **Can it run without a model?** The ingest always does. The rest needs a model provider; without one,
  the `fake` provider replays hand-written sample answers, for tests and demos only.
- **Is the Anthropic API required?** It is one provider, chosen per deployment. It is the only billed
  provider built today; Bedrock EU and others are designed, not built
  ([models and tokens](../reference/models-and-tokens.md), [model providers](model-providers.md)).
- **What uses tokens?** Only the six model roles of the model step. Ingest and every code check use none.

## The picture

```mermaid
flowchart LR
  subgraph S[Sources, read-only]
    NC[Nextcloud share]
    GD[Google Drive folder]
    FO[Local folder]
  end
  subgraph I[Ingest: code, no model, 0 tokens]
    L[List and fetch] --> X[Extract text<br/>into passages]
    X --> D[Copies and versions]
    D --> P[Masking preview<br/>and token estimate]
  end
  subgraph M[Model step: tokens count here]
    C[claims] --> T[summarize, compare:<br/>landscape and contradictions]
    T --> SEL[candidate search by code,<br/>then select]
    SEL --> TR[triage per requirement]
    TR --> PR[prepare: actions<br/>and interview questions]
  end
  subgraph H[People]
    DEC[Decisions] --> AUD[Auditor confirms<br/>or disputes]
  end
  S --> I
  P -->|optional masking| M
  M --> K{Code checks every quote,<br/>sets priority and readiness}
  K --> H
  H --> R[Overview, report,<br/>xlsx export, audit log]
```

## 1. Sources and connectors

Three connectors exist; each can only list and read, never write
([ADR 0008](adr/0008-read-only-connectors.md), [connectors](../reference/connectors.md)):

| Connector | How it reads | What the organisation provides |
|---|---|---|
| Nextcloud | WebDAV listing and download on the configured host only | A dedicated account that receives the audit folder as a read-only share, and an app password for it |
| Google Drive | A service account with the `drive.readonly` scope | A folder shared with the service account as Viewer |
| Local folder | Files below one directory, no network | Off by default; for local runs and tests |

Today the operator configures the sources (environment variables); organisations cannot connect their
own yet (roadmap phase 3). There is no document upload: documents stay in Nextcloud or Drive. SharePoint
and OneDrive are not built (phase 7). Uploading a file exists only for an organisation's own standard,
on the Standards page ([own standards](../reference/own-standards.md)).

## 2. Ingest: code only

A **scan** is one run over the sources. Its first part, the **ingest**, is plain code and calls no
model, so it uses no tokens ([ingest without a model](../reference/ingest-without-model.md)):

- list every file, fetch it into memory and hash it; the file itself is dropped after extraction
  ([ADR 0004](adr/0004-no-source-file-retention.md)); the extracted text, quotes and metadata are kept;
- extract text into passages with an anchor (page, heading, sheet and rows) from PDF with a text layer,
  DOCX, XLSX, Markdown and plain text;
- mark what could not be read, with a reason: a scanned PDF without text, encrypted, empty, too large,
  an image;
- find identical copies and versions of one document, and pick one to analyse;
- count what masking would replace (when the instance can mask), and estimate the model step's tokens.

**Ingest only** on the Dashboard stops there: you see what was read and what the model step will cost
before anything is sent. The overview keeps showing the last analysed scan.

## 3. Landscape, triage and preparation: the model step

The **landscape** is not the ingest. It needs a model: it is what the documents *say*, per topic, and
where they disagree. After an ingest, **Start the model step** runs these roles, each its own model
call ([model provider](../reference/llm-provider.md)):

| Role | Part | What it does |
|---|---|---|
| `claims` | landscape | Reads each document once and lists what it says, with a literal quote |
| `summarize` | landscape | Summarises each topic from the claims |
| `compare` | landscape | Finds contradictions between the claims of a topic |
| `select` | triage | Code first searches candidate passages per requirement (up to 200); the model keeps at most 24 |
| `triage` | triage | Judges each requirement on those passages: covered, minor gap, major gap or ask in the interview |
| `prepare` | preparation | Writes the action and the interview questions per open requirement |

**Start scan** runs ingest and model step in one go. Either way, with a cloud model, the screen offers
to mask personal data first ([masking](../reference/masking.md)).

What code does with every answer, whatever the model:

- a quote counts only if it occurs word for word in the passage that was sent
  ([ADR 0005](adr/0005-quotes-verified-by-code.md)); a finding without a verified quote is never shown
  as supported;
- a gap that rests on absence becomes "Unclear: ask" unless the requirement asks for documented
  information;
- priority, action types, order and the readiness verdict are set by code, never by a model
  ([readiness rule](../reference/glance-rule.md)).

## 4. People decide, the auditor confirms

Every state is a **proposal** until a person decides. Owners and consultants record a decision per
requirement and per contradiction; decisions are append-only and survive the next scan. An auditor
confirms or disputes a decision and never decides. The Audit page holds the audit plan; the report and
the xlsx export (seven sheets) are what you hand over; the audit log records who did what
([roles](../reference/screens.md#roles)).

## 5. Rescans

Accepted model answers are cached by their exact request. A rescan of unchanged documents costs no
tokens; a changed document costs its own claims, the topics it touches and the requirements whose
passages changed ([cost model](../reference/pricing-cost-model.md#rescans-unchanged-documents-are-not-read-again)).

## How we know it works, and the limits

Every evaluation runs the real pipeline on **synthetic documents we wrote ourselves** (fictional
organisations), against **gold answers we wrote ourselves**. No customer documents, no independent
auditor yet.

| What | Set | Result | Report |
|---|---|---|---|
| ISO/IEC 27001:2022, 15 requirements in scope | Demo set: 18 files of a fictional company, Noordwal Demo B.V. | Every threshold of the demo spec met; 5 of 5 planted contradictions found | [25 Dec](../reference/eval-2026-12-25.md), [variance](../reference/eval-2026-12-25-variance.md) |
| ISO/IEC 27001:2022, all 123 requirements | Two fictional organisations, a 40-person SaaS company and a 200-person logistics company, 15 and 14 documents | **Not passed**: the logistics set met every threshold in five of five runs; the SaaS set proposed two physical controls as covered that only an interview can settle, in every run; no gold major gap proposed as covered | [2 Jan](../reference/eval-2027-01-02-iso27001-full.md) |
| ISO 9001:2015, 12 requirements in scope | Same demo set | 9 of 12 within the accepted states (75 %); the demo spec sets no threshold for it | [25 Dec](../reference/eval-2026-12-25.md) |
| SOC 2, BIO 1.04, ENSIA (BIO2, DigiD, Suwinet), NEN 7510, ISO/IEC 27017, 27018, 27701 | One small synthetic set per framework | Each passed its thresholds, five runs | [framework evaluations](../reference/framework-evals.md) |
| An organisation's own standard | Three fictional companies | Passed, five runs each | [25 Dec](../reference/eval-2026-12-25-own-standard.md) |
| Masking | Planted identifiers; demo set masked against unmasked | See [masking](../reference/masking.md#measured) | |

Limits, said plainly:

- **Scope is a subset, except once.** The demo scope is 15 of 123 requirements of ISO/IEC 27001 and 12 of 53
  of ISO 9001; the framework sets test 6 to 18 requirements per pack; only the full ISO/IEC 27001 evaluation
  covers every requirement of a pack, and it did not pass ([norm packs](../reference/norm-packs.md)).
- **Our own gold.** The gold answers are ours; for the cloud and privacy packs they were re-graded blind
  by another model after a first failed run ([blind re-grade](../reference/framework-evals.md#blind-re-grade-of-a-gold-set)).
  No independent auditor has compared them yet; an evaluation on a public real document set against an
  independent gap analysis is planned [#46](https://github.com/MWest2020/theauditflow/issues/46).
- **The model is stricter than the gold.** On the demo set the real model proposes 5 covered, 15 minor,
  2 major and 5 ask; the hand-written sample answers say 13 covered. Several of the extra minor gaps are
  defensible; only a consultant can settle which.
- **Small sets.** 15 to 18 documents per set; more and more varied organisations are planned [#44](https://github.com/MWest2020/theauditflow/issues/44). Selection at real size (250 documents) is measured on
  cost only, not on quality ([model choice](../reference/model-choice.md)).
- **Not an internal audit.** The product shows whether there is evidence of an internal audit and a
  management review and what it lacks; it does not replace them. Harder variants of both are still to be
  tested [#45](https://github.com/MWest2020/theauditflow/issues/45).
- **Models vary.** In ten runs of the demo set on 30 December, 26 of 27 requirements kept the same state
  in every run; one moved between "Unclear: ask" and "Minor gap"
  ([masking on against off](../reference/eval-2026-12-30-masking-5plus5.md),
  [variance](../reference/eval-2026-12-25-variance.md)).

The starter packs hold no text of any standard: clause numbers, a short label and our own question
([ADR 0007](adr/0007-norm-packs-without-standard-text.md)).
