---
status: current
last_reviewed: 2026-12-22
---

# Brief: redesign the app as a story, add a site, design previews first

From the owner, 2026-12-22, after a walk through the whole app at `lantri.westerweel.work`.
The app works and the content is good, but it does not tell a story and it is heavy to read.

**Order of work: design previews first.** Mail them to the owner at his westerweel.work
address. The owner and the agent review them together before anything is built. Fable may be
used for this work.

## Goal

Someone walks through the app from start to end and never has to work out what the next step
is. At the end there is a package like the owner's earlier audits: a one-pager (at most four
pages) that points to the evidence, with the evidence as appendices.

## Structure

0. **Overview** (the introduction). Answers one question: where do we stand? One meter or bar
   per standard: which standards are covered and how far (covered, decided, confirmed). One
   button "continue where you were". Drill down to details from here.
1. **Preparation.** Which standards, which scope and why, which sources. Does not exist yet:
   standards and scope are fixed.
2. **Landscape.** What is our landscape, are the sources right? Visual: the architecture of the
   company in one picture (sources, documents, topics, owners), with gaps and contradictions
   coloured. The current lists go below it as detail.
3. **Triage.** What the documents cover per requirement, highest priority first.
4. **Auditing.** Deciding and confirming per requirement. Today this hides behind Triage; the
   Audit page only holds the plan and the export.
5. **Report.** The one-pager, plus the package (the current long report and the xlsx as
   appendices).

The menu follows these chapters, numbered, with a status per chapter (done, in progress, not
yet) and a clear next step on every screen.

## Chat

A chat panel on every screen for questions. It answers from the documents that were read and
their quotes, and names its sources.

## What gets in the way today

- The menu is Overview, Dashboard, Analysis, Report, Audit. Landscape and Triage are sub-tabs,
  and Analysis opens on Triage.
- Overview and Dashboard overlap and use three measures for the same question ("Not yet in
  control", "10 of 27 ready", "score 37 of 100"). Pick one. Dashboard can go; the scan details
  belong in Preparation or Landscape.
- Overview has no meter, only red crosses and lists of conditions.
- Report is one long page with all 27 requirements, not a one-pager.
- The Auditor/Director switch is always visible but changes almost nothing.
- Too many disclaimers per screen (yellow bar, "not a certification", "finding aid", footer).
  Once is enough.
- Technical detail on screen: pipeline steps, tokens, operator-cli, hashes, the internal
  Nextcloud host name.
- "Decided by the auditor" appears when an Owner decides, with "Not yet confirmed by an
  auditor" below it. As Owner there was no button to confirm.
- Members shows "Loading..." first; the breadcrumb starts at Dashboard, not Overview.
- The interface is English and the quotes are Dutch. Propose a language.

Keep what is good: literal quotes with their location, contradictions side by side, silent
topics, versions and duplicates, interview questions per role, the audit log, and the chain
requirement, quote, document.

## Site

A public site that explains the product. The owner holds `lantri.nl` and `theauditflow.nl`.
Propose which one is the main site, what the other does (redirect), and where the app lives.
The site tells the same story: landscape, triage, audit preparation, read-only, quotes as
evidence.

## What the owner wants to see first

1. Design previews (screens or a clickable preview): Overview with meters, the menu as a story,
   Landscape as a map, the one-pager, the chat panel, and the home page of the site. Two
   variants where that helps.
2. A proposal for the domains and the language.
3. What is built after that, and in which order.

## Checked in the walk-through

Worked: every screen loads without console errors; saving a decision updates the state, the
counters and the audit log; reverting to the proposal works; the links between requirement,
quote, document and contradiction are consistent.

Not tested: starting a scan, the xlsx export, printing, marking actions done, adding members,
and a scan with a real model on this instance. Report which of these work.
