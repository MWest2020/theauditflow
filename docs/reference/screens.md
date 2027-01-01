---
status: current
last_reviewed: 2027-01-01
---

# Screens and buttons

Every screen of the app, what it shows, what each button does and when to use it. The order of work is
in [your first scan](../how-to/first-scan.md); the concept in [how it works](../explanation/how-lantri-works.md).
Screenshots: a local instance on the synthetic demo set with the `fake` provider (see the note in the
first-scan page). Design background: [dashboard design](../explanation/dashboard-design.md).

## On every screen

| Element | What it does |
|---|---|
| Banner (yellow) | Says what data this instance holds: synthetic documents only, and whether a model is called |
| Brand, top left | The organisation's name and logo, with the product name under it; opens the Overview |
| **Overview · Dashboard · Analysis · Report · Audit** | The five main screens, below |
| **Detail \| Summary** | The same data in two orders; see [Detail and Summary](#detail-and-summary). A view preference, not a permission |
| Profile button (initials) | Who you are, your role, **Detail \| Summary** on small screens, switch or create an organisation, the pages for members, standards, masking, style and the audit log, **Sign out** |
| Footer | The read-only note, the note that starter packs hold no text of a standard, and **Help**, a link to these docs |

![The profile menu of an owner](../how-to/img/screen-profile-menu.png)

## Detail and Summary

One switch, two emphases of the same facts. Detail is for the consultant and the auditor who work
through the findings; Summary for a director who wants the standing first. Both reach everything.

| Place | Detail | Summary |
|---|---|---|
| Dashboard order | Open work, top blockers, then readiness and coverage | Readiness and coverage first, then top blockers, then open work |
| Top blockers | With priority | Without priority |
| **Analysis** opens on | Triage | Landscape |
| Triage table | Clause number first | Label first |
| Records and the report | Identical | Identical |

The choice stays in the link, so a shared link opens in the same view. Where the switch changes
little, it is to be explained or hidden [#38](https://github.com/MWest2020/theauditflow/issues/38).

![The Dashboard in the Summary view](../how-to/img/screen-dashboard-summary.png)

Not to be confused with **Details**, the metadata card on a document record (below), or with
**Record and decision**, the link under each contradiction card.

## Overview

The first screen after sign-in: is the organisation in control, as far as the documents and recorded
decisions show? Use it to see the standing at a glance and to find what blocks it.

- The verdict: **In control**, **Not yet** or **Unknown**, from the [readiness rule](glance-rule.md).
  "Readiness check · scope is a subset · not a certification".
- One card per standard: the verdict, a strip with one cell per requirement in scope coloured by state,
  covered / decided by a person / confirmed by the auditor, and the six **conditions**. Each failing
  condition is a link to exactly the requirements behind it.
- **See what's not in order** (or **Open the dashboard**, **See what's missing**): opens the Dashboard.
- **Where is the audit?**: the audit plan; **Plan the audit** (owner, consultant); **Audit page**,
  **Report**, **Export (xlsx)**.
- **Sources**: each source with "connected", "read-only", files read and not read;
  **Sources and what was not read** opens that list.
- **How this is decided**: unfolds the rule and its conditions per standard.

Before the first scan the Overview shows **Three steps to your first overview** with **Start scan**.

## Dashboard

"Audit preparation": the working screen. Use it to scan and to pick up open work.

**Scan panel**

| Control | What it does |
|---|---|
| **Ingest only** | Reads the sources, extracts text, finds copies, versions and unreadable files, previews masking and estimates the model step. No model, no tokens |
| **Start scan** | Ingest and model step in one go |
| **Start the model step** | After an ingest only: runs the model roles on what the ingest stored |
| Masking for this scan | With a cloud model: mask first, or send as written ([masking](masking.md)) |
| Step boxes | Progress per step, "n of m" |
| Usage line | Model calls (answered from earlier scans), tokens used of the budget, failed attempts, USD at list price for a billed provider |
| **n documents, m not read** | Unfolds every document with its source and status: read, unreadable (with reason), skipped (identical copy, unsupported type) |
| **Findings per chapter** | While a scan runs: provisional states per chapter as soon as it is triaged |

Only owners and consultants see the buttons; everyone sees the state. One scan runs at a time per
organisation.

**Below the scan panel**

- Readiness bar: requirements ready, the verdict, major gaps, decided by a person, confirmed by the
  auditor; **Report**.
- **Open work**, one tile each, every tile a link to a filtered list: major gaps, minor gaps,
  unclear (ask), open contradictions, interviews to hold, awaiting a decision, open actions, documents
  read. **All actions** opens the action list.
- **Top blockers**: the five most important open items, each a link to its record.
- **Sources**, and **Readiness and coverage**: the readiness score with its formula, and per standard
  covered of in scope with the state strip and legend.

## Analysis

Three sub-screens, chosen in the second row: **Landscape**, **Triage**, **Interviews and gaps**.

### Landscape

What the documents say, where they live and what could not be read. Use it to understand the
document set before judging it.

| List | Shows |
|---|---|
| **Topics** | Per topic the statements with their source document, a marker for open contradictions, "Gaps here" with the requirements; silent topics (nothing said) at the end |
| **Documents** | Name, source, status with reason, modified, author; filter by status and source |
| **Duplicates and versions** | Identical files and versions of one document, with the one analysed marked primary |
| **Sources** | Per source the check result, read-only check, seen, read and skipped with reasons |

![Landscape, Topics](../how-to/img/screen-landscape.png)

### Triage

What the documents cover, per requirement, highest priority first. Use it to go through the findings.

- **Requirements**: filters by standard, state (covered, minor gap, major gap, unclear: ask, not
  applicable), priority and decision (awaiting, decided), and **Filter by text**. Each row: clause and
  label (a link to the record), "based on quotes" or "based on absence", contradiction marker, standard,
  state, priority, proposed or decided.
- **Contradictions**: one card per contradiction with both quotes side by side, the topic, the
  requirements it affects and **Record and decision**.

![Triage, Requirements](../how-to/img/screen-triage.png)

![Triage, Contradictions](../how-to/img/screen-contradictions.png)

### Interviews and gaps

What to do and whom to ask before the audit.

- **Actions**: one per open gap, with priority and its reason, type (change document, find evidence,
  interview, resolve contradiction, read by hand), the requirement and status. **Edit** changes the text
  in place (**Save**, **Cancel**); **Done** and **Drop** close it; **Reopen** brings it back. Owners and
  consultants only.
- **Interview questions**: grouped by role, each with its requirement. **Print interview sheet** opens a
  printable sheet for one role with room for the answer and where the evidence is.

![Interviews and gaps, Actions](../how-to/img/screen-interviews.png)

## Records

A row or tile leads to a record. Records are the same in Detail and Summary.

- **Requirement**: state and whether it is proposed or decided, priority with its reason, our question
  (or the requirement text of an own standard, if the owner opened it to your role), **Why**, and the
  **Evidence**: each quote with document, source, path and anchor. **What the model saw** unfolds the
  cited passages as sent, next to the original (masked scans show placeholders there). **Decision**:
  radio buttons with the proposal preselected, a note, **Save decision**, and **Back to the proposal**
  once decided. **Previous / Next awaiting decision** step through open ones. **Auditor confirmation**:
  **Confirm** or **Dispute** (a note is required to dispute), auditors only. Then linked contradictions,
  the action, interview questions and the same subject in the other standard.
- **Document**: **Details** (source, path, status, modified, author, file type, text hash), the quotes
  taken from it, what cites it, and its duplicates; **Use as primary from the next scan** on a copy or
  older version (owner, consultant).
- **Contradiction**: both quotes, what differs, the requirements affected, and **Confirm** or
  **Dismiss** (a note is required to dismiss).
- **Topic**: its statements with quotes open, the documents and contradictions on it.

## Report

The printable **Audit preparation report** for all standards, or one with `?standard=`. Use it to hand
over or to read offline. Contents: where you stand, top blockers, documents, then per standard every
requirement with state, quotes and source, the contradictions and the interview plan. **Print** opens the
browser's print dialog (choose "save as PDF" there); the navigation is left out of the print.

## Audit

The plan, what the auditor has confirmed, and what to hand over.

- **Audit plan**: **Plan the audit** or **Edit plan**: audit date, auditor, firm, scope; **Save plan**,
  **Cancel**, **Remove the plan**. Owner and consultant.
- **Report and export**: **Report**, **Export (xlsx)** (seven sheets: Scan, Landscape, Actions,
  Interview, Requirements, Contradictions, Documents), **Audit log** (owner and auditor).
- **Confirmed by the auditor**: per standard confirmed, disputed, outdated (confirmed, then the decision
  changed) and not yet reviewed, each a link.

![Audit](../how-to/img/screen-audit.png)

## Pages in the profile menu

| Page | Who | What |
|---|---|---|
| **Members** | Owner | Add people by e-mail with a role, change a role, remove; rename the workspace |
| **Standards** | All read; owner and consultant change | The starter packs (one question per clause in our own words; planned: own questions per clause) and the organisation's own criteria (policies, procedures, internal controls, a customer's requirements; never the text of an ISO or NEN standard): **Load your own criteria** (no model reads the file), **Check and edit**, **Activate** (owner, confirming the text is the organisation's own or its licence allows AI processing), scope per standard, **Save the scope**, who may read an own standard's text ([own standards](own-standards.md)) |
| **Masking** | All see the setting; the owner switches it; owner and consultant see and edit the lists | The masking setting, the dictionary (always masked), the never-mask list and **Try it** (mask a sample text, nothing stored or sent) ([masking](masking.md)) |
| **Organisation style** | Owner | Display name, logo, primary colour (refused below WCAG AA contrast) |
| **Audit log** | Owner, auditor | Who did what, codes and ids only, newest first |

![The Masking page](../how-to/img/screen-masking.png)

## Roles

| Role | May |
|---|---|
| Owner | Everything in the workspace: scan, decide, export, members and roles, masking, style, audit log |
| Consultant | Start scans, decide, change actions, choose primaries, plan the audit, export |
| Auditor | Read, export, audit log, **confirm or dispute** decisions; never decides |
| Viewer | Read and export |
