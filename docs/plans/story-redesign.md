---
status: draft
last_reviewed: 2026-12-23
---

# Plan: the app as a story (design previews, nothing built yet)

This plan answers the owner's [brief of 22 December 2026](../how-to/story-redesign-brief.md). It
covers **design previews only**. Nothing in `web/` or `site/` changes until the owner and the agent
have looked at the previews together.

For each chapter the plan says what it is for, what changes from today, and a rough effort. The last
sections hold the open questions, each with a default, and a proposed build order.

## The previews

The previews are static HTML in the app's own design system. The tokens come from
`web/src/styles.css`, and the state colours, icons and quote figure come from
[the dashboard design](../explanation/dashboard-design.md). The data is the synthetic Noordwal set in
`eval/demo/sample.yaml`. Requirement labels and questions come from the norm packs, in our own
words, with no text of a standard.

Every screen uses the same fixed scenario:

- The story is halfway through chapter 4: 9 of 27 requirements are decided and 3 are confirmed by
  the auditor.
- Next up is ISO 9001 8.2.1, the 10th of 27.
- The audit is on 2 March 2027.

The previews are in [`design/story-2026-12/`](../../design/story-2026-12/):

| File | What it shows | Shots |
| --- | --- | --- |
| `00-overview.html` | 0 Overview, variant A: where we stand, one meter per standard, "Continue where you were" | 1280 and 390, light and dark; with the chat open |
| `00-overview-b.html` | 0 Overview, variant B: one headline sentence, with the measures placed on the story line | 1280, 390 |
| `00-overview-nl.html` | Variant A in Dutch, for the language question | 1280 |
| `00-continue-flow.html` | The "continue where you were" flow in three frames | 1280 |
| `01-preparation.html` | 1 Preparation: standards, scope and why, the audit, sources, people | 1280, 390 |
| `02-landscape.html` | 2 Landscape, variant A: the company as one picture, by source, with the lists below | 1280 and 390, light and dark; with the chat open; not yet checked |
| `02-landscape-b.html` | 2 Landscape, variant B: the same picture, by owner | 1280, 390 |
| `03-triage.html` | 3 Triage: priority bands, evidence opened inline, no decision form | 1280, 390 |
| `04-auditing.html` | 4 Auditing: queue, evidence, decision; the owner's view and the auditor's view | 1280 and 390, light and dark |
| `04-auditing-done.html` | 4 Auditing finished, with one dispute | 1280, 390 |
| `05-report.html` | 5 Report: the package, draft state, appendices A to F | 1280, 390 |
| `05-summary-print.html` | The summary in print: 4 A4 pages, each finding pointing to its appendix | 1280, 390, PDF |
| `05-appendix-b.html` | A sample of appendix B, evidence per requirement | 1280, PDF |
| `06-chat.html` | The chat: answers with citations, and what it cannot answer | 1280, 390 |
| `06-chat-entry.html` | The "Ask" entry on every screen, with suggested questions per chapter | 1280, 390 |
| `07-site-home.html` | Home page of the public site, in Dutch, telling the same story | 1280 and 390, light and dark |
| `07-site-home-b.html` | Site variant B: opens with one real contradiction | 1280, 390 |

`render.mjs` builds the PNGs into `out/png/`, one contact sheet per chapter into `out/sheets/` and
the print PDFs into `out/print/`. Only the contact sheets and the PDFs are committed. The PNGs can be
rebuilt at any time; a copy of the full set sits outside the repository with the agent.

To render again you need Playwright and a Chromium build. The memory cap keeps the host safe:

```
CHROME=<chrome or chrome-headless-shell> PLAYWRIGHT=<path to playwright/index.mjs> \
  systemd-run --user --scope -p MemoryMax=2000M -p MemorySwapMax=0 \
  node design/story-2026-12/render.mjs [file prefix]
```

- **Product name.** The script fills it in from `DISPLAY_NAME`, or from the default in `config.py`.
  The mockups only hold `{{DISPLAY_NAME}}`.
- **Checks on every shot:** no horizontal scroll, exactly one `h1`, 44 px targets at 390 px, and no
  leftover placeholders.
- **Print limit.** It fails a print page that runs over its page limit. The summary prints to 4
  pages and the appendix sample to 2.

## The flow

```
0 Overview ──"Continue where you were"──▶ the chapter and the item you were on
   │
   ▼
1 Preparation ─▶ 2 Landscape ─▶ 3 Triage ─▶ 4 Auditing ─▶ 5 Report
 standards,       one picture,    what the     decide and    summary ≤ 4 pages
 scope + why,     "the sources    documents    confirm, one  + appendices A–F,
 audit, sources   are right"      cover        at a time     draft until all decided
```

- **The menu is the story.** It shows the chapters numbered 0 to 5, each with a status (done, in
  progress with a count, or not yet) as an icon and a word. It is a stepper row at 1280 px and a
  "Chapter 4 of 5 · Auditing" toggle at 390 px.
- **Every chapter ends with a next-step bar.** It says exactly what happens next and has one primary
  button. A quiet link leads back to the previous chapter.
- **The Overview's next step is its first block.** "Continue where you were" names the chapter, the
  requirement, the place in the queue and the last visit before you click. After "Save and next",
  the next requirement is already open.
- **Ask is on every screen.** It opens a panel on the right at 1280 px and a full sheet at 390 px.
  The panel's suggested questions follow the chapter.
- **One measure family for "where do we stand".** It counts covered by documents, decided by a
  person, and confirmed by the auditor, with one cell per requirement. There is no score out of 100
  and no "n of m ready".
- **One disclaimer**, in the footer. "Sample data" becomes a small chip in the header instead of the
  yellow bar.
- **No Detail | Summary switch.** The screens follow the role: an owner decides, an auditor confirms
  or disputes.
- **No technical detail** on screen: no pipeline steps, tokens, hashes or host names.
- **Breadcrumbs start at Overview.**

## Per chapter: purpose, change, effort

Effort is in working days for one builder, including tests and docs. These are rough figures, to be
fixed per openspec change.

| Chapter | Purpose | What changes from today | API or data needed | Effort |
| --- | --- | --- | --- | --- |
| Shell | Menu as story, status per chapter, next step, Ask, one disclaimer | Menu Overview · Dashboard · Analysis · Report · Audit becomes 0–5. The Detail/Summary switch, the yellow bar and the repeated disclaimers go. Breadcrumbs start at Overview. Members no longer shows "Loading..." first | Chapter status per workspace, derived on the server | 2 |
| 0 Overview | Where do we stand? | The hero verdict with six conditions and red crosses becomes three meters per standard and one "Continue" card. The Dashboard goes away; its scan details move to 1 and 2, and its blockers to 3 | A "where you were" pointer per user: the last decided requirement and the next undecided one, or for an auditor the next awaiting confirmation | 1.5 |
| 1 Preparation | Which standards, which scope and why, which sources, when is the audit | New. The audit plan moves here from the Audit page; the sources panel and the scan button move here from the Dashboard. Mostly read-only: "Change" links mark what becomes editable later | Fields for the scope reason and for the audit date, auditor and firm (the plan exists) | 1.5 |
| 2 Landscape | What is our landscape, are the sources right? | New picture: sources → documents → topics → owners. Contradictions, silent topics, files not read, version pairs and gaps are marked with icon and word. "The sources are right" closes the chapter. Today's lists stay below as detail | Owner role per document (today `author` is free text); requirement keys for silent topics; who confirmed the sources, when, and a note per check | 3–4 |
| 3 Triage | What the documents cover per requirement, highest priority first | The 27-row table with four filter groups becomes priority bands (look at these first / then / ask someone / covered). Rows open inline with their quotes and contradiction pair. There is no decision form here any more | One server-side queue order with band and position, shared with 4; an evidence summary per requirement | 1 |
| 4 Auditing | Decide and confirm, one at a time | New focused screen: queue, evidence, decision, "Save and next". This fixes the role bug: an owner's decision reads "Decided by Ingrid Bakker (owner)" and the owner sees "Waiting for the auditor"; only the auditor sees Confirm and Dispute. The Audit page goes; plan and export move to 1 and 5 | Proposal, decision and confirmation as separate fields; `can_decide`, `can_confirm` and `can_dispute`; the server refuses confirming your own decision and needs a reason to dispute | 2.5–3 |
| 5 Report | The package: summary of at most 4 pages, appendices A–F | The one long page becomes appendix B. The summary is new: page 1 holds where we stand, the major gaps and the contradictions; pages 2–3 the findings per standard; page 4 actions, interviews and the appendix index. Every finding points to "→ B-04" or "→ C-01". The xlsx becomes appendix F. The package says "Draft" until every requirement is decided | Server-side PDF from the same HTML with a page-count gate of 4; appendix assembly with stable numbering; a draft flag in PDF and xlsx; overflow rules for long real-world text | 3–4 |
| Chat | Questions about the documents, with sources | New. Each answer says what it rests on (documents, prepared questions, or "can't"). Quotes are numbered citations, checked word for word. Refusals still help: no standard text, nothing outside the files that were read, no "will we pass" | A model call with retrieval over stored quotes, topics, contradictions, proposals and questions; a word-for-word citation check; counts from the database; questions in the audit log; canned answers in sample mode | 6–8, or 1.5 for sample mode only |
| Site | Explains the product, tells the same story | Rebuilt around chapters 1–5 with small HTML illustrations; what it is not; privacy as a plan; the offer | Icons inlined (the site allows no scripts); DNS and making it public need the owner's yes | 1.5, plus 0.5 for DNS |
| Language | Interface in the documents' language | The Dutch variant of the Overview shows the proposal | A Dutch version of `web/src/strings.ts`, a language per workspace, and Dutch norm-pack labels (own words) | 2–3 |

Total: roughly 25–30 working days, of which the chat is the largest single part.

## What stays

These stay as they are:

- literal quotes with their location;
- contradictions side by side;
- silent topics;
- versions and duplicates;
- interview questions per role;
- the audit log;
- the chain requirement → quote → document.

The previews use all of them, often earlier in the story than today.

## Independent critique

A second model (Gemini, through agy, read-only) walked through every screen as a first-time
quality coordinator. It asked one question of each screen: "do I ever have to work out the next
step?" Its verdict was that the macro story works. The stepper, the single meter family,
"Continue where you were" and the next-step bars give a clear sense of place. It found friction and
honesty gaps in the details.

Applied in the previews:

- **Timeline.** Decisions were dated before the scan they came from. The scan is now 14 December, the landscape check 15 December, the decisions 17–19 December and the
  confirmations 21 December. The welcome-back note now counts 3 confirmations.
- **Summary page 1.** It no longer promises that every minor gap "can be closed on paper". Expired
  driver certificates and holding reviews are real follow-up. Page 4 now has actions for all five
  contradictions.
- **Site.** The hero claim "no quote, no finding" contradicted the findings based on absence. It now
  reads "a quote as evidence, or 'not shown'". The triage bars carry counts per standard, the site has
  a menu at 390 px, and the Dutch terms match the Dutch Overview.
- **Chat.** The actions read "Add interview question (role)", with "Nothing is sent." There is one
  disclaimer instead of three, suggestions hide once a conversation starts, citation targets are
  larger, and "New conversation" appears in the panel.
- **Auditing.** There is one primary action per screen: the next bar no longer repeats "Save and
  next". The auditor's "To confirm" list shows only the 6 waiting items, in order. The done screen has
  a button to answer the dispute. "10 of 27" stays visible at 390 px.
- **Landscape.**
  - The unchecked state has the confirm action in the bottom bar.
  - The lists below the picture are real tabs.
  - The picture switches to cards when the chat narrows the page.
  - Filenames no longer break inside the extension.
  - Owner names read "Management (Directie)".
- **Report.** While the package is a draft, "Continue at 8.2.1" is the primary button and the PDF
  download is secondary. The internal phrase "today's long report" is gone.
- **Consistency.** Role names and "Google Drive" are now the same on every screen. Meter cells meet
  3:1 contrast. Appendix B-01 now quotes the handbook it cites.

Not applied; listed for the build:

- **Phone print preview.** At 390 px the summary is a scaled A4 miniature, which is hard to read. A
  stacked reading view, with "A4 preview" as a toggle, belongs in the build.
- **Chat per chapter.** The suggested questions and placeholders differ slightly between the
  chapters and the chat entry page. They are to be generated from one list when built.
- **Landscape length at 390 px.** The picture itself is about 2,900 px tall. Collapsing documents per
  source is a build decision.
- **Triage with the chat open.** At a 900 px page width the reason column gets narrow and the rows
  tall. Triage needs its own layout for that width.
- **Duplicate primary-looking links.** A few remain in the 390 px next bars and are left for the
  build pass.

The full critique is kept with the agent's experiment notes.

## Open questions, each with a default

1. **Overview A or B?** A is organised per standard; B is organised per chapter, with a headline
   sentence. *Default: A, with B's one-sentence headline on top.*
2. **Landscape by source (A) or by owner (B)?** *Default: A as the picture, B behind the "By owner"
   switch that A already shows.*
3. **When is a chapter done?** *Default:*
   - 1 is done when standards, scope, sources and the audit date are set.
   - 2 is done when a person confirms "the sources are right".
   - 3 is done when the scan's proposals exist.
   - 4 is done when every requirement is decided; confirmations are counted separately and do not
     block it.
   - 5 is done when the package has been built after the last decision.
4. **What happens with a disputed decision?** *Default: it stays the owner's decision, the package
   shows both views, and the package is no longer a draft once every requirement is decided.*
5. **Which language?** *Default: Dutch interface for Dutch workspaces, English as the second
   language (a workspace setting). Quotes always stay in the document's language. The repository and
   docs stay English.*
6. **Domains.** *Default:*
   - `lantri.nl` is the main site.
   - `theauditflow.nl` redirects to it with a 301.
   - The app lives on its own host, `app.lantri.nl`, so the site can be public without a login
     while the app keeps its login.
   - Dev stays on its current preview host.
   - Nothing goes public before the owner's explicit yes.
7. **Chat: when, and with which model?** *Default:*
   - Build it after chapters 0–5.
   - The demo gives canned answers to the suggested questions only, with free typing off and the
     panel labelled "Sample data".
   - The real chat uses an EU-hosted model.
   - Questions and answers go into the audit log, with the audit log's retention.
8. **Triage order.** The previews rank covered-but-contradicted requirements (8.2.1, A.5.24,
   A.8.13) before the "ask someone" ones, because a contradiction can be closed on paper. Today 8.7
   is 11th. *Default: the order in the previews.*
9. **"Review due" after one year.** With the scan in December 2026, all 15 sample documents are
   older than a year, so the signal says nothing. *Default: keep the one-year rule, show it as one
   summary line rather than per document, and move some sample dates so the demo shows a mix.*
10. **Action owners.** The sample data has none. *Default: propose one from the document author or
    the interviewed role, labelled "proposed".*
11. **Editing scope and sources in Preparation.** *Default: read-only in the first build, with the
    "Change" links leading to the current settings; editing scope is its own change later.*
12. **Sample-data notice.** The earlier design made the yellow bar mandatory on every view. *Default:
    a header chip on every view, plus one notice on first sign-in.*

## Proposed build order (after the review)

Each step is one openspec change and one PR, and the app stays usable after each.

1. **Shell and Overview A.** Covers the menu as the story, statuses, the next-step bar, "Continue",
   one disclaimer, and removing the Dashboard and the view switch. This is the largest visible gain
   and unblocks the rest.
2. **4 Auditing.** Covers the focused queue and the role-correct confirm.
3. **3 Triage bands.**
4. **1 Preparation.**
5. **5 Report.** Covers the summary of at most 4 pages, the appendices and server-side PDF.
6. **2 Landscape picture.**
7. **Dutch interface.**
8. **Site rebuild and domains**, after the owner's public yes.
9. **Chat**, first sample mode, then the real model.

## Not covered here

The brief also lists things that were not tested in the walk-through: starting a scan, the xlsx
export, printing, marking actions done, adding members, and a scan with a real model on the
instance. This design pass did not test them. They are a separate check on the running app.
