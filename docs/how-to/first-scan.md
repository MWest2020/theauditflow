---
status: current
last_reviewed: 2027-01-01
---

# Your first scan: from sign-in to report

Step by step on the demo workspace (Noordwal Demo B.V., synthetic documents). What each step does
behind the screen is in [how it works](../explanation/how-lantri-works.md); every button is in
[screens](../reference/screens.md).

**About the screenshots.** They were taken on 1 January 2027 from a local instance with the same
build and the same synthetic demo set, with the `fake` provider, which replays the hand-written sample
answers instead of calling a model. That is why the yellow banner says "No AI model here" and why the
figures differ from a real model scan of the same set (31 December: 5 covered, 15 minor gaps, 2 major
gaps, 5 to ask, against 13, 7, 2 and 5 in the screenshots). The "can write: check the share" warning on
the two folders is local too: those folders are writable on disk. On the dev preview the sources are
the Nextcloud share and the Drive folder, and the scan panel says which provider makes the model calls.

## Before you start

- An address that may sign in. On the dev preview (`https://lantri.westerweel.work`) that list is
  `ALLOWED_USERS`, set by the operator; an owner of the workspace then adds you under **Members** with a
  role. Only an **owner** or a **consultant** can start a scan.
- At least one source connected. The operator connects them today; the Overview lists them.

## 1. Sign in and land on the Overview

Open the address and sign in (on the dev preview through Google, via the Keycloak login). You land on
the **Overview**. A workspace that was never scanned shows three steps: connect a source, run the first
scan, read the overview.

![First run: three steps, the sources panel and the audit card](img/first-scan-1-first-run.png)

Check the **Sources** panel on the right: every source should say **read-only**. "Can write: check the
share" means the account behind the source could write; the product still cannot, but fix the share.

## 2. Optional: ingest only

Open **Dashboard**. The **Scan** panel at the top has two buttons:

- **Ingest only** reads and extracts every document, finds copies, versions and unreadable files,
  counts what masking would replace, and estimates the tokens of the model step. No model is called and
  no tokens are used.
- **Start scan** does the ingest and the model step in one go.

Use **Ingest only** the first time on a new folder: it tells you what will be read and what it will
cost before anything leaves the instance.

![The scan panel after Ingest only: counts, the estimate and Start the model step](img/first-scan-2-ingested.png)

Read the line under "Ingested without a model": documents to analyse, unreadable, skipped, copies or
older versions, and "The model step will use about N tokens (budget M)". Open **18 documents, 3 not
read** to see every file with its status and the reason it was not read (a scanned PDF without text,
an image, an identical copy).

## 3. Choose masking, then start the model step

With a cloud model, a box **Masking for this scan** appears above the buttons:

- **Mask personal data first, restore it in the results** (proposed when the instance can mask);
- **Send the text as written**.

If the owner switched masking on for the organisation (profile menu, **Masking**), every scan masks and
the choice is fixed. See [masking](../reference/masking.md).

Then click **Start the model step** (after an ingest) or **Start scan**. The step boxes fill in:
read and extract, duplicates and versions, mask personal data, what each document says, landscape,
contradictions, requirements, actions and questions. While the scan runs, **Findings per chapter**
shows provisional states as soon as a chapter is triaged. On the demo set with a real model a
whole scan took 192 to 212 seconds in the measured scans of 30 and 31 December; the first-run card still says
"a minute".

![The scan panel after the model step, with the document list opened](img/first-scan-3-finished.png)

The line under the steps is the cost of this scan: model calls (and how many were answered from earlier
scans), tokens used of the budget, failed attempts, and "USD x at list price" with a billed provider.
In this screenshot the same documents were scanned a second time: 76 answers came from the cache and
the scan used 0 tokens.

## 4. Read the Overview

Back on **Overview**: one verdict for the organisation (**In control**, **Not yet** or **Unknown**) and
one card per standard with the six conditions of the [readiness rule](../reference/glance-rule.md).
Every failing condition is a link to the requirements behind it. **See what's not in order** opens the
Dashboard.

![Overview after a scan: verdict, one card per standard, conditions](img/first-scan-4-overview.png)

## 5. Work through the Dashboard

The **Dashboard** shows the scan, how many requirements are ready, the open work as tiles (major gaps,
minor gaps, unclear, contradictions, interviews, awaiting a decision, open actions, documents read),
the top blockers, the sources, and readiness per standard. Every tile opens a filtered list; every
blocker opens its record.

![Dashboard in the Detail view](img/first-scan-5-dashboard.png)

## 6. Check the evidence and decide

Open a requirement, for example the first top blocker. The record shows the proposed state, our
question, why, and the evidence: the literal quote with its document, folder and anchor. "Based on
absence" means the proposal rests on what was not found. Open the source document at the path shown and
check the quote: the document is the evidence, not the screen.

![A requirement record: state, evidence, and the decision form](img/first-scan-6-requirement.png)

In **Decision** the proposal is preselected. Pick what you conclude, add a note (required for "Not
applicable"), and click **Save decision**. **Previous awaiting decision** and **Next awaiting
decision** walk through everything still open. An auditor sees **Confirm** and **Dispute** instead.

## 7. Report and export

**Report** is the printable audit preparation report: where you stand, top blockers, documents, then
every requirement per standard with quotes, contradictions and the interview plan. **Print** opens the
browser's print dialog (save as PDF there). **Export (xlsx)** on the Overview and the Audit page
downloads one workbook with seven sheets: Scan, Landscape, Actions, Interview, Requirements,
Contradictions, Documents.

![The audit preparation report](img/first-scan-7-report.png)

## 8. Plan the audit

On **Audit**, **Plan the audit** records the date, the auditor, the firm and the scope; the Overview then
counts down to it. The same page shows how many decisions the auditor has confirmed or disputed, and
links the report, the export and the audit log.

## What this cost

- The ingest: 0 tokens.
- One full demo scan with a real model, profile `economy`, masking on, prompt cache: about 440,000
  tokens and USD 0.22 to 0.23 at list price (30 and 31 December); without the prompt cache about
  USD 0.31.
- A rescan of unchanged documents: 0 tokens.

Where to see it and what counts: [models and tokens](../reference/models-and-tokens.md).
