---
status: draft
last_reviewed: 2026-12-30
---

# Dashboard design

Design for the screens in `web/`: a dashboard that answers "where do we stand", an analysis level
that answers "what does it look like and what is open", and a detail level that shows the evidence.
It replaces the single three-tab screen. It is written to be built without further questions; where
the design needs something from the API that is not planned yet, section 10 lists it.

The product name is provisional. Every place that shows it reads `display_name` from the payload or
the `{{DISPLAY_NAME}}` placeholder in `index.html`; this page calls it "the tool".

All numbers in the wireframes are illustrative. The screen shows what the API sends. The wireframes
in section 4 are the first draft; where the built screens differ, section 11 says how and why.

## 1. Information architecture

### Three levels

| Level | Question it answers | Views |
| --- | --- | --- |
| 1 Dashboard | Where do we stand? | `dashboard` |
| 2 Analysis | What does the landscape look like, what has been triaged, which interviews and gaps are open? | `analysis/landscape`, `analysis/triage`, `analysis/interviews` |
| 3 Reporting and detail | Show me the evidence; give me something to hand over | `requirement`, `document`, `contradiction`, `topic`, `report`, xlsx export |

Every view is a list or a record. A level-1 tile opens a level-2 list that is already filtered; a
level-2 row opens a level-3 record. That is the whole navigation model: tile, row, record.

### Global frame (every view)

Top to bottom, always in this order:

1. Skip link.
2. Sample-data banner (mandatory on every view, including sign-in, errors and the report).
3. Top bar: brand (display name), primary navigation `Dashboard · Analysis · Report`, view switch
   `Detail | Summary`, `Export to Excel`, `Sign out`.
4. On analysis views only: sub-navigation `Landscape · Triage · Interviews and gaps`.
5. On detail views only: breadcrumb.
6. `main` with one `h1`.
7. Footer with the read-only note and the "no text of the standard; subset only" note.

### Route table

Hash routes. The path selects the view, the query selects filters and the view (`view=detail` or
`view=summary`, always present, left out of the examples below). Keys are
URL-encoded (`iso27001-2022:A.5.18` becomes `iso27001-2022%3AA.5.18`).

| Route | View id (tile `target.view`) | Shows |
| --- | --- | --- |
| `#/` | | Redirects (replace) to `#/dashboard` |
| `#/dashboard` | `dashboard` | Readiness, coverage per standard, open-work tiles, top blockers, sources and scan status |
| `#/analysis` | | Redirects (replace) to `#/analysis/triage` for the detail view, `#/analysis/landscape` for the summary view |
| `#/analysis/landscape?list=topics` | `landscape.topics` | Topics with statement count line from the API, contradiction marker, documents; silent topics below. Default list |
| `#/analysis/landscape?list=documents&status=unreadable&source=nextcloud` | `landscape.documents` | Document table: name, source, status with reason, modified, author. `status` and `source` are optional exact-value filters |
| `#/analysis/landscape?list=duplicates` | `landscape.duplicates` | Duplicate and version groups with the primary marked and the differences |
| `#/analysis/landscape?list=sources` | `landscape.sources` | Sources with check result, read-only check, seen / read / skipped and skip reasons |
| `#/analysis/triage?list=requirements&standard=iso27001-2022&state=major&priority=high&decided=false&q=backup` | `triage.requirements` | Requirement table in API order (highest priority first). All filters optional; `q` is the text box above the table (substring of clause, label or standard). Default list |
| `#/analysis/triage?list=contradictions&standard=iso27001-2022` | `triage.contradictions` | Contradiction cards, each with both quotes side by side |
| `#/analysis/interviews?list=actions&type=interview&standard=…&priority=high` | `interviews.actions` | Action table, one per open gap: priority with reason, type, text, source link, role, status. Default list |
| `#/analysis/interviews?list=questions&role=it` | `interviews.questions` | Interview questions grouped by role; `role` narrows to one role |
| `#/requirement/<key>` | `requirement` | One requirement: state, decision, our question, rationale, quotes with document and anchor, linked contradictions, actions, questions, other requirements citing the same documents |
| `#/document/<id>` | `document` | One document: name, source, path, modified, author, status; the quotes taken from it by anchor; requirements, contradictions and topics citing it; duplicate group |
| `#/contradiction/<id>` | `contradiction` | Both quotes, explanation, topic, affected requirements (all standards), linked action |
| `#/topic/<key>` | `topic` | Statements with their quotes open, documents, contradictions on the topic |
| `#/report?standard=iso9001-2015` | `report` | Printable report; `standard` optional (default: all standards, one section each) |

The export is not a view: `Export to Excel` in the top bar and at the top of the report is a plain
download link to `links.export_xlsx`.

Unknown routes and unknown keys render a "Not found" view inside the frame with a link to the
dashboard. Unknown query parameters are ignored; an unknown filter value shows the empty state of the
list, not an error.

### Where each dashboard tile leads (one click)

The API sends the target with each tile; the screen maps `target.view` and `target.params` to a route
with the table above. The expected mapping:

| Tile | Leads to |
| --- | --- |
| Requirements ready | `#/report` |
| Coverage, one tile per standard | `#/analysis/triage?list=requirements&standard=<pack>` |
| Major gaps | `#/analysis/triage?list=requirements&state=major` |
| Minor gaps | `#/analysis/triage?list=requirements&state=minor` |
| Unclear: ask | `#/analysis/triage?list=requirements&state=unclear_interview` |
| Open contradictions | `#/analysis/triage?list=contradictions` |
| Interviews to hold | `#/analysis/interviews?list=questions` |
| Awaiting a decision | `#/analysis/triage?list=requirements&decided=false` |
| Open actions | `#/analysis/interviews?list=actions` |
| Documents | `#/analysis/landscape?list=documents` |
| Each top blocker | The record it is about: `#/requirement/<key>`, `#/contradiction/<id>` or `#/document/<id>` |
| Sources line | `#/analysis/landscape?list=sources` |

A tile is one link. It has no inner links or buttons.

### Breadcrumbs and back

- Level 1 and 2 have no breadcrumb; the top bar and sub-navigation say where you are
  (`aria-current="page"`).
- Level 3 has a breadcrumb with the canonical parent, not the click history:
  - requirement: `Dashboard › Triage · <standard> › <clause>`
    (parent link: `#/analysis/triage?list=requirements&standard=<pack>`)
  - contradiction: `Dashboard › Triage · Contradictions › <id>`
  - document: `Dashboard › Landscape · Documents › <name>`
  - topic: `Dashboard › Landscape · Topics › <label>`
  - report: none (it is in the primary navigation).
- The browser Back button is the "return to where I was" control. Moving to another view adds a
  history entry; changing a filter inside a list replaces the current entry. Back from a record
  therefore returns to the list with its filter intact, because the filter is in the URL.
- On Back, scroll position is restored and focus goes to the row or tile that opened the record
  (matched on its `data-key`); if it is gone, focus goes to the `h1`.
- On forward navigation, scroll goes to the top and focus goes to the `h1`.

### The eight core actions within three clicks

Counted from the loaded dashboard.

| # | Action | Path | Clicks |
| --- | --- | --- | --- |
| 1 | Start a scan | `Start scan` button in the dashboard header (before the first scan it is the primary button of the empty state) | 1 |
| 2 | See a topic's statement with its quote | `Analysis` → `Landscape` in the sub-navigation (the summary view lands there directly) → topic title → topic record, quotes open | 3 (summary 2) |
| 3 | See a requirement's quote with document and anchor | Any gap or coverage tile → requirement row → record shows quotes, document name and anchor without expanding anything | 2 |
| 4 | Record a decision | `Awaiting a decision` tile → requirement → `Save decision` (the proposed state is preselected in the radio group, so saving confirms the proposal). Choosing another state first is one more click; that is deliberate: a decision is never recorded by a single stray click | 3 |
| 5 | See a contradiction's two quotes | `Open contradictions` tile; each card in the list shows both quotes | 1 |
| 6 | Change an action | `Open actions` tile (or `All actions`) → `Edit` on the action row (the row becomes an inline form, focus in the text field) → `Save`. `Done` or `Drop` is the second click | 3 (2 for status) |
| 7 | See the questions for one role | `Interviews to hold` tile → role chip | 2 |
| 8 | Download the export | `Export to Excel` in the top bar | 1 |

Decision and action controls are rendered only when the API offers the write operation (section 10).
The tool never writes to source documents; these writes go to the tool's own record.

## 2. Emphasis: detail and summary

One payload, one set of views, two orders. The switch is a view preference, not a permission:
both views can reach everything.

### How the switch works

- A two-option control in the top bar: `Detail | Summary` (until 23 December 2026 `Auditor |
  Director`, renamed because it clashed with the Auditor role; detail is the auditor's and
  consultant's emphasis, summary the director's). It is a pair of links with
  `aria-current="true"` on the active one, not a form control.
- The view is the query parameter `view=detail` or `view=summary` (the old values `auditor` and
  `director` still open the same views and are rewritten), and it is always in the URL:
  the link builder writes it into every internal link, so a shared link opens in the same view.
- The last choice made with the switch is kept in `localStorage` (`view`) and is read only on a bare
  entry (`#/` or no hash). A URL with a path but no `view` is the detail view; the router adds the
  parameter with a history replace.
- Switching keeps the current route and filters.

### What differs

| Place | Detail | Summary |
| --- | --- | --- |
| Dashboard order | 1 Open work tiles. 2 Top blockers with the sources beside them. 3 Readiness and coverage | 1 Readiness and coverage. 2 Top blockers with the sources beside them. 3 Open work tiles |
| Tile labels and sub-lines | The API's labels | The same labels: one vocabulary for both roles |
| Readiness tile | "n of m ready", the verdict, "n of m confirmed by the auditor", the score meter, the explanation | The same, with a larger value and the components as a list |
| Top blockers | Title, detail, state badge, priority | Title, detail, state badge |
| `#/analysis` lands on | Triage | Landscape |
| Triage table | Clause before the label | Label first; clause in the sub-line |
| Report | Same content and order for both | Same |

Records (requirement, document, contradiction, topic) are identical in both views: evidence does not
have an executive version.

The order is a fixed layout per view keyed on tile id. It is not derived from the data.

## 3. Visual system

Calm, dense, flat. Borders instead of shadows, one accent colour, hue reserved for triage state.
No gradients, no illustrations, no animation beyond a 120 ms colour transition on hover and focus.

### Colour tokens

Custom properties on `:root`; the dark set applies under `prefers-color-scheme: dark` unless
`data-theme="light"`, and under `data-theme="dark"`. There is no theme toggle in this version.

| Token | Role | Light | Dark |
| --- | --- | --- | --- |
| `--bg` | Page | `#f5f6f8` | `#101316` |
| `--surface` | Tiles, cards, tables, top bar | `#ffffff` | `#181c20` |
| `--surface-2` | Table header, quote background, sunken areas | `#eceef2` | `#20252a` |
| `--selected` | Current nav item, active filter chip | `#e3f0ef` | `#1c302f` |
| `--line` | Hairlines, dividers (decorative) | `#d7dbe1` | `#2e353c` |
| `--line-strong` | Borders of inputs, buttons, chips; meter track edge | `#7f8894` | `#77828e` |
| `--ink` | Text, KPI values | `#15181c` | `#e8eaed` |
| `--ink-2` | Secondary text, labels, sub-lines | `#48515c` | `#b4bcc5` |
| `--ink-3` | Tertiary text: anchors, metadata, table header text | `#626b76` | `#96a0ab` |
| `--accent` | Links, primary button, readiness meter fill | `#175e59` | `#6fc2ba` |
| `--accent-ink` | Text on `--accent` | `#ffffff` | `#0c1716` |
| `--focus` | Focus ring | `#1a5fd0` | `#8cb8f0` |
| `--banner-bg` / `--banner-ink` / `--banner-line` | Sample-data banner | `#fff4cf` / `#5c4400` / `#9a7200` | `#3a2f10` / `#f5dc9a` / `#b8963a` |

State colours. Each state has a text colour, a tint for badges and a solid for accents (tile edge,
strip cells, icons on plain surface).

| State (API value) | Label | Icon | Text light / dark | Tint light / dark | Solid light / dark |
| --- | --- | --- | --- | --- | --- |
| `conform` | Covered | check in a circle | `#17663a` / `#8fd6a6` | `#e4f3ea` / `#173022` | `#2a8a55` / `#4cae75` |
| `minor` | Minor gap | triangle, outline | `#7a4a00` / `#f1c27a` | `#fdf0d5` / `#382a12` | `#b26a00` / `#d69e2e` |
| `major` | Major gap | octagon, filled, with a bar | `#9b1c1c` / `#f3a29b` | `#fbe4e2` / `#3c1d1b` | `#c73a32` / `#e5645c` |
| `unclear_interview` | Unclear: ask | question mark in a circle | `#3d3d9c` / `#b9b9f5` | `#e9e9fb` / `#27284a` | `#5b5bd6` / `#8a8af0` |
| `not_applicable` | Not applicable | dash in a circle | `#48515c` / `#b4bcc5` | `#eceef2` / `#272c31` | `#7f8894` / `#77828e` |
| `not_assessed` | Not assessed | dotted circle | as not applicable | as not applicable, with a dashed border | as not applicable |

Token names: `--st-covered`, `--st-covered-bg`, `--st-covered-solid`, and the same for `minor`,
`major`, `ask`, `na`. Tones on tiles and blockers use the same five names plus `neutral`.

Priority has no hue. It is a three-bar signal glyph in `--ink` plus the word: three bars filled
"High", two "Medium", one "Low", none "None" (glyph omitted). This keeps red for "major gap" only and
keeps a high-priority covered item from reading as a problem state.

Contrast was computed with the WCAG 2.x relative-luminance formula for every pair below; all meet
AA (4.5:1 for text, 3:1 for non-text):

| Pair | Light | Dark |
| --- | --- | --- |
| `--ink` on `--bg` / `--surface` / `--surface-2` | 16.5 / 17.8 / 15.3 | 15.5 / 14.2 / 12.8 |
| `--ink-2` on `--bg` / `--surface` / `--surface-2` | 7.5 / 8.1 / 6.9 | 9.7 / 8.9 / 8.1 |
| `--ink-3` on `--bg` / `--surface` / `--surface-2` | 5.0 / 5.4 / 4.7 | 7.0 / 6.5 / 5.8 |
| `--accent` on `--bg` / `--surface` / `--surface-2` / `--selected` | 7.0 / 7.6 / 6.5 / 6.5 | 9.0 / 8.2 / 7.4 / 6.7 |
| `--accent-ink` on `--accent` | 7.6 | 8.8 |
| State text on its tint: covered / minor / major / ask / n.a. | 6.1 / 6.6 / 6.7 / 7.5 / 6.9 | 8.3 / 8.5 / 7.6 / 7.6 / 7.3 |
| State text on `--surface` (lowest of the five) | 7.0 | 8.5 |
| State solid on `--surface` (non-text): covered / minor / major / ask / n.a. | 4.3 / 4.2 / 5.2 / 5.4 / 3.6 | 6.2 / 7.2 / 5.2 / 5.7 / 4.4 |
| State solid on `--surface-2` (lowest of the five, non-text) | 3.1 | 4.0 |
| `--line-strong` on `--bg` / `--surface` / `--surface-2` (non-text) | 3.3 / 3.6 / 3.1 | 4.8 / 4.4 / 4.0 |
| `--focus` on `--bg` / `--surface` / `--surface-2` (non-text) | 5.4 / 5.9 / 5.0 | 9.1 / 8.4 / 7.5 |
| `--banner-ink` on `--banner-bg`; `--banner-line` on `--banner-bg` (non-text) | 8.4; 4.0 | 9.8; 4.7 |

`--line` (1.4:1) is decorative only: nothing depends on seeing it. State solids are never used as
text colour. Colour is never the only signal: every state shows its icon and its label, every
priority shows its glyph and its word, and the current navigation item has a 2 px underline as well
as the tint.

### Type

`system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`. Base 16 px on
`html`; sizes in `rem`. Numbers in tiles, tables and meters use `font-variant-numeric: tabular-nums`.

| Token | Size / line height | Weight | Use |
| --- | --- | --- | --- |
| `--t-kpi` | 1.75rem / 2rem (28 / 32) | 600 | Tile value |
| `--t-kpi-lg` | 2.5rem / 2.75rem (40 / 44) | 600 | Readiness value in the large tile |
| `--t-h1` | 1.25rem / 1.75rem (20 / 28) | 600 | Page title |
| `--t-h2` | 1rem / 1.5rem (16 / 24) | 600 | Section title |
| `--t-h3` | 0.875rem / 1.25rem (14 / 20) | 600 | Card title, table caption |
| `--t-body` | 0.875rem / 1.25rem (14 / 20) | 400 | Body, table cells, quotes |
| `--t-small` | 0.8125rem / 1.125rem (13 / 18) | 400 | Tile label (weight 500), sub-lines, badges (weight 500), table headers (weight 600) |
| `--t-micro` | 0.75rem / 1rem (12 / 16) | 400 | Anchors, metadata, footer |

No uppercase labels, no letter-spacing tricks, no italics for quotes (a quote is marked by its left
rule and its caption). Clause numbers use the same font with tabular numerals, not monospace.

### Spacing, radius, borders

- Spacing scale (4 px base): `--s-1` 4, `--s-2` 8, `--s-3` 12, `--s-4` 16, `--s-5` 24, `--s-6` 32,
  `--s-7` 48.
- Radius: 6 px for tiles, cards, tables; 4 px for badges, chips, buttons, inputs.
- Borders: 1 px `--line` around every surface; no shadows.
- Focus: `outline: 2px solid var(--focus); outline-offset: 2px` on every focusable element.
- Targets: 44 px minimum height for buttons, navigation items, chips and tiles; table rows 40 px
  (36 px at 1280 and up, where a pointer is the norm; the row link still spans the full row).

### Grid

| Name | Width | Designed at | Columns | Gutter | Page padding |
| --- | --- | --- | --- | --- | --- |
| S | below 640 px | 390 | 2 | 8 px | 16 px |
| M | 640 to 1099 px | 768 | 6 | 12 px | 24 px |
| L | 1100 px and up | 1280 | 12 | 16 px | 24 px, content max 1232 px, centred |

Dashboard spans (the summary order moves the blocks, spans stay):

| Block | L | M | S |
| --- | --- | --- | --- |
| Open-work tiles (eight, in API order) | 4 per row | 2 per row | 1 per row |
| Blocker list | span 8 | full width | full width |
| Sources | span 4, beside the blockers | full width | full width |
| Requirements ready | one third | full width | full width |
| Coverage per standard | one third each | half each | full width |

With three or more standards the coverage tiles wrap, 3 per row at L, 2 at M, 1 at S. Nothing scrolls
horizontally at any width from 390 px.

The top bar is one row of 48 px at L and M. At S it wraps to three short rows (brand with `Export`
and `Sign out`; the primary navigation; the view switch); nothing is hidden behind a menu.
The sub-navigation is a single wrapping row of links at every width.

### Tile anatomy

```
┌▌───────────────────────────┐   ▌ 3 px left edge in the tone's solid colour
│▌ ⬣ Major gaps              │   icon (16 px, tone text colour) + label, 13/18, weight 500, --ink-2
│▌ 2                         │   value, 28/32, weight 600, --ink, tabular
│▌ 1 ISO 9001 · 1 ISO 27001 ›│   sub-line, 13/18, --ink-2; chevron, aria-hidden
└▌───────────────────────────┘   padding 16, min-height 96, radius 6, 1 px --line
```

- The whole tile is one `a`. Its content, in DOM order, is label, value, sub-line, then a visually
  hidden "Open <target name>"; that sequence is its accessible name. No `aria-label` override.
- Value is `--ink` always. Tone shows only in the 3 px edge and the icon. The tone comes from the
  API (`neutral` when there is nothing to worry about); the screen never decides it.
- No deltas, arrows, sparklines or "vs last scan": there is one scan (comparison is a later phase).
- A value with a denominator ("12 of 20") is written out with "of", never as a bare fraction.
- Hover: border `--line-strong`. Focus: the ring. No lift, no shadow.
- Tiles sit in a `ul`; each tile is an `li`.

### The two small visuals

Both are SVG built with `createElementNS`, `aria-hidden="true"`, with the same facts as text beside
them. No chart library, no canvas.

- Readiness meter: `svg` with `viewBox="0 0 100 4"` and `preserveAspectRatio="none"`, stretched to
  the tile width, 8 px high. A track `rect` (width 100, `--surface-2`, 1 px `--line-strong` edge) and
  a fill `rect` whose `width` attribute is the score as sent. Fill is `--accent` at every score: the
  tool has no calibrated threshold for "good", so it does not colour one. Text equivalent: the value
  "58 of 100" above it and the formula in words below it.
- State strip (coverage tile): one 10 × 10 px cell per requirement in scope, 2 px apart, wrapping,
  in the order the API sends, each cell filled with its state's solid colour (not applicable and not
  assessed: outline only). Showing cells instead of a proportional bar needs no arithmetic in the
  screen and makes it visible that the scope is a subset. Text equivalent: the legend directly under
  it, one item per state with icon, label and the count from the API, and the line "12 of 20 in
  scope covered".

### Tables and cards

- Tables for sets of comparable records: requirements, documents, actions, decisions, sources.
  Real `table` at every width. At S the low-value columns are hidden and their content moves into the
  first cell's sub-line (standard, basis); at most three columns remain.
- Cards for things with a prose body: contradictions, topics, blockers, quotes, statements.
- A table row has exactly one link: the name in its first cell (clause and label, or the document
  name). The link is not stretched over the row, so the text of a row stays selectable. The action
  table has no row link; `Edit`, `Done`, `Drop` are buttons in the last cell.
- The requirement and document tables have a plain text box above them that hides rows not
  containing the typed text. It never reorders.
- Filter chips above a table are links (`aria-current="true"` when active) with the count the API
  gives for that value; a chip without an API count shows no number. The screen does not count rows.
- Standard is shown as a neutral outlined tag with the short name (`9001`, `27001`), never a hue.

### Quotes

```
│ Toegangsrechten worden elk jaar beoordeeld door de eigenaar van het systeem.
│ Informatiebeveiligingsbeleid v3.1 · Google Drive · Heading: 4 Toegang
```

`figure` with `blockquote` (`lang` from the document, `nl` in the demo) on `--surface-2`, 3 px left
rule in `--line-strong`; `figcaption` in `--t-micro`: document name (link to the document record),
source, anchor. Quote text is never truncated.

### Density rules

- One screen, one `h1`, at most four sections. A section that needs a fifth becomes a list view.
- Lists show 14 px rows with one line of sub-text at most; prose lives in records.
- No nested cards. No card inside a table cell.
- Empty space is not filled: a short list is short.
- Records put the answer first (state, decision), the reason second (rationale), the evidence third
  (quotes), the relations last.

## 4. Wireframes

### Dashboard, 1280 px, auditor view

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Sample data · Voorbeelddata. Made-up documents of a fictional company and fixed example answers. …   │
├──────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ ▣ <name>    Dashboard   Analysis   Report              [Detail|Summary]   [Export to Excel] Sign out│
├──────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Noordwal Demo B.V.                                                                                   │
│ Audit preparation: ISO 9001:2015 and ISO/IEC 27001:2022                         h1                   │
│ Scanned 21 Dec 2026, 21:46 · 2 sources reachable · read-only                    [Start scan]         │
│                                                                                                      │
│ Open work                                                                  All actions ›     h2      │
│ ┌▌──────────────┐┌▌──────────────┐┌▌──────────────┐┌▌──────────────┐┌▌──────────────┐┌▌─────────────┐│
│ │ ◷ Awaiting    ││ ⬣ Major gaps  ││ △ Minor gaps  ││ ? Unclear: ask││ ≠ Open contra-││ ☰ Interviews ││
│ │   decision    ││               ││               ││               ││   dictions    ││   open       ││
│ │ 23            ││ 2             ││ 5             ││ 6             ││ 3             ││ 14           ││
│ │ of 23 proposed││ 1 in 9001 ·   ││ 2 in 9001 ·   ││ 2 in 9001 ·   ││ 3 topics     ›││ questions ·  ││
│ │              ›││ 1 in 27001   ›││ 3 in 27001   ›││ 4 in 27001   ›││               ││ 5 roles     ›││
│ └───────────────┘└───────────────┘└───────────────┘└───────────────┘└───────────────┘└──────────────┘│
│                                                                                                      │
│ Top blockers                                                h2      ┌───────────────────────────────┐│
│ ┌──────────────────────────────────────────────────────────────────┐│ ▤ Documents                   ││
│ │ 1  ⬣ No internal audit carried out            [9001] [27001] 9.2 ││ 12 seen                       ││
│ │      No programme or report found; the management review says    ││ 9 read · 1 unreadable ·       ││
│ │      there were no audit results this year.                    › ││ 2 skipped · 2 duplicate groups››
│ ├──────────────────────────────────────────────────────────────────┤└───────────────────────────────┘│
│ │ 2  ≠ Backup retention: 30 days against 14 days    [27001] A.8.13 │                                 │
│ │      Policy and procedure disagree.                            › │                                 │
│ ├──────────────────────────────────────────────────────────────────┤                                 │
│ │ 3  ? ICT continuity not described anywhere        [27001] A.5.30 │                                 │
│ │      No document addresses it; ask IT and the supplier manager.› │                                 │
│ └──────────────────────────────────────────────────────────────────┘                                 │
│                                                                                                      │
│ Readiness and coverage                                                                      h2       │
│ ┌──────────────────────────────┐┌──────────────────────────────┐┌──────────────────────────────┐     │
│ │ Readiness                    ││ ISO 9001:2015                ││ ISO/IEC 27001:2022           │     │
│ │ 58 of 100                    ││ 5 of 8 in scope covered      ││ 7 of 15 in scope covered     │     │
│ │ ████████████░░░░░░░░░        ││ ■■■■■■■■                     ││ ■■■■■■■■■■■■■■■              │     │
│ │ Covered share of the scope,  ││ ✓ Covered 5  △ Minor 2       ││ ✓ Covered 7  △ Minor 3       │     │
│ │ less open major gaps and     ││ ⬣ Major 1    ? Ask 0         ││ ⬣ Major 1    ? Ask 4         │     │
│ │ contradictions.            › ││ 8 of the clauses in scope;   ││ 15 of 93 Annex A controls +  │     │
│ │                              ││ not a full assessment      › ││ 5 clauses; not a full …    › │     │
│ └──────────────────────────────┘└──────────────────────────────┘└──────────────────────────────┘     │
├──────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Read-only: this tool cannot change your documents. Quotes are checked by code …                      │
│ No text of the standard is shown here. Subset only: not a full assessment. Use your own licensed copy│
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Summary view at 1280: `Readiness and coverage` moves to the top with the readiness tile in its
large form (value 40 px, formula, component list), then `Top blockers` at span 8 with `Documents`
beside it, then `Open work`.

### Dashboard, 390 px, summary view

```
┌────────────────────────────────────┐
│ Sample data · Voorbeelddata.       │
│ Made-up documents of a fictional … │
├────────────────────────────────────┤
│ ▣ <name>                  [Menu ▾] │
├────────────────────────────────────┤
│ Noordwal Demo B.V.                 │
│ Audit preparation: ISO 9001:2015   │
│ and ISO/IEC 27001:2022             │
│ Scanned 21 Dec 2026, 21:46         │
│                                    │
│ Where you stand                    │
│ ┌────────────────────────────────┐ │
│ │ Readiness                      │ │
│ │ 58 of 100                      │ │
│ │ ███████████░░░░░░░░            │ │
│ │ Covered share of the scope,    │ │
│ │ less open serious gaps and     │ │
│ │ contradictions.              › │ │
│ └────────────────────────────────┘ │
│ ┌────────────────────────────────┐ │
│ │ ISO 9001:2015                  │ │
│ │ 5 of 8 in scope covered        │ │
│ │ ■■■■■■■■                       │ │
│ │ ✓ 5  △ 2  ⬣ 1  ? 0  (labels)  ›│ │
│ └────────────────────────────────┘ │
│ ┌────────────────────────────────┐ │
│ │ ISO/IEC 27001:2022             │ │
│ │ 7 of 15 in scope covered       │ │
│ │ ■■■■■■■■■■■■■■■                │ │
│ │ ✓ 7  △ 3  ⬣ 1  ? 4  (labels)  ›│ │
│ └────────────────────────────────┘ │
│                                    │
│ What blocks you most               │
│ ┌────────────────────────────────┐ │
│ │ 1 ⬣ No internal audit carried  │ │
│ │     out                        │ │
│ │   No programme or report found.│ │
│ │   Both standards · 9.2       › │ │
│ ├────────────────────────────────┤ │
│ │ 2 ≠ Backup retention: 30 days  │ │
│ │     against 14 days          › │ │
│ └────────────────────────────────┘ │
│                                    │
│ Open work           All actions ›  │
│ ┌▌─────────────┐ ┌▌─────────────┐  │
│ │ ⬣ Serious    │ │ △ Smaller    │  │
│ │   gaps       │ │   gaps       │  │
│ │ 2          › │ │ 5          › │  │
│ └──────────────┘ └──────────────┘  │
│ ┌▌─────────────┐ ┌▌─────────────┐  │
│ │ ? Needs a    │ │ ≠ Documents  │  │
│ │ conversation │ │   disagree   │  │
│ │ 6          › │ │ 3          › │  │
│ └──────────────┘ └──────────────┘  │
│ ┌▌─────────────┐ ┌▌─────────────┐  │
│ │ ☰ Interviews │ │ ◷ Waiting for│  │
│ │   to hold    │ │   the auditor│  │
│ │ 14         › │ │ 23         › │  │
│ └──────────────┘ └──────────────┘  │
│ ┌────────────────────────────────┐ │
│ │ ▤ Documents   12 seen          │ │
│ │ 9 read · 1 unreadable · 2 skip›│ │
│ └────────────────────────────────┘ │
├────────────────────────────────────┤
│ Read-only … No text of the         │
│ standard … Subset only.            │
└────────────────────────────────────┘
```

At S the legend under a state strip keeps its labels; they wrap to two lines ("(labels)" above is
shorthand for the wireframe width).

### Triage list, 1280 px

```
│ ▣ <name>    Dashboard   Analysis   Report              [Detail|Summary]   [Export to Excel] Sign out│
│ Landscape    Triage    Interviews and gaps                                        sub-navigation     │
├──────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Triage                                                                                  h1           │
│ What the documents cover, per requirement. Highest priority first.                                   │
│                                                                                                      │
│ [Requirements] [Contradictions 3]                                             list switch (links)    │
│                                                                                                      │
│ Standard  [All] [ISO 9001:2015] [ISO/IEC 27001:2022]                                                 │
│ State     [All] [⬣ Major gap 1] [△ Minor gap 3] [? Unclear: ask 4] [✓ Covered 7] [– Not applicable 0]│
│ Decision  [All] [Awaiting decision]                                                                  │
│                                                                                                      │
│ ┌────────┬──────────────────────────────────────┬──────────┬───────────────┬──────────┬────────────┐ │
│ │ Clause │ Requirement                          │ Standard │ State         │ Priority │ Decision   │ │
│ ├────────┼──────────────────────────────────────┼──────────┼───────────────┼──────────┼────────────┤ │
│ │ 9.2    │ Internal audits                      │ [27001]  │ ⬣ Major gap   │ ▮▮▮ High │ Proposed   │ │
│ │        │ Based on absence                     │          │               │          │            │ │
│ │ A.5.18 │ Access rights reviewed and removed   │ [27001]  │ △ Minor gap   │ ▮▮▮ High │ Proposed   │ │
│ │        │ Based on quotes · 1 contradiction    │          │               │          │            │ │
│ │ 6.1.2  │ How risks are assessed               │ [27001]  │ △ Minor gap   │ ▮▮▯ Med. │ Decided    │ │
│ │ …      │                                      │          │               │          │            │ │
│ └────────┴──────────────────────────────────────┴──────────┴───────────────┴──────────┴────────────┘ │
```

State chip counts appear when one standard is selected (the API gives counts by state per standard)
and when none is selected (the API gives totals); with a decision or priority filter on top, chips
show no numbers. The scope note of the selected standard is the table caption. At M the `Standard`
column folds into the sub-line; at S only `Requirement` (clause above label), `State` and `Priority`
(glyph with hidden text) remain.

### Requirement record, 1280 px

```
│ Dashboard › Triage · ISO/IEC 27001:2022 › A.5.18                                     breadcrumb      │
│                                                                                                      │
│ A.5.18  Access rights reviewed and removed                                              h1           │
│ [27001] ISO/IEC 27001:2022 · documented information required                                         │
│                                                                                                      │
│ ┌─────────────────────────────────────────────────────────────┐ ┌──────────────────────────────────┐ │
│ │ State                                                 h2    │ │ Decision                   h2    │ │
│ │ △ Minor gap    proposed, not yet decided                    │ │ Record what you conclude.        │ │
│ │ ▮▮▮ High priority: linked to an open contradiction          │ │ Note (optional) [______________] │ │
│ │                                                             │ │ [✓ Covered] [△ Minor gap ·Proposed]│
│ │ Our question                                          h2    │ │ [⬣ Major gap] [? Unclear: ask]   │ │
│ │ Are access rights reviewed at planned times and removed     │ │ [– Not applicable]               │ │
│ │ when someone leaves?                                        │ └──────────────────────────────────┘ │
│ │                                                             │ ┌──────────────────────────────────┐ │
│ │ Why                                                   h2    │ │ Linked                     h2    │ │
│ │ Access rights are reviewed and removed on leaving, but the  │ │ Contradiction                    │ │
│ │ review interval differs between policy and procedure.       │ │  ≠ C1 Access review interval   › │ │
│ │                                                             │ │ Actions                          │ │
│ │ Evidence · based on quotes                            h2    │ │  ▮▮▮ Change document: align the  │ │
│ │ │ De toegangsrechten worden elke twee jaar herbeoordeeld    │ │      access procedure …        › │ │
│ │ │ door de systeemeigenaar.                                  │ │ Interview questions              │ │
│ │ │ Procedure toegangsbeheer v2.0.docx · Nextcloud ·          │ │  none                            │ │
│ │ │ Heading: 2 Herbeoordeling                                 │ │ Same documents also cited by     │ │
│ │                                                             │ │  [27001] A.5.15 Access is        │ │
│ │                                                             │ │          requested and approved ›│ │
│ │                                                             │ │  [9001] 7.5 Documents are        │ │
│ │                                                             │ │          controlled            › │ │
│ └─────────────────────────────────────────────────────────────┘ └──────────────────────────────────┘ │
```

Two columns at L (8 + 4); one column at M and S with `Decision` directly under `State`. When the basis
is absence, `Evidence` reads "No quote: this proposal rests on what was not found. Searched 9
documents; 1 could not be read." with a link to the unreadable documents. Each state button submits
at once; the result is announced in a status line ("Decision recorded: Minor gap. Undo"). `Not
applicable` requires the note. Document names in captions link to the document record.

### Document record, 1280 px

```
│ Dashboard › Landscape · Documents › Informatiebeveiligingsbeleid v3.1               breadcrumb       │
│                                                                                                      │
│ Informatiebeveiligingsbeleid v3.1                                                       h1           │
│ ✓ Read · Google Drive · Google Doc                                                                   │
│                                                                                                      │
│ ┌──────────────────────────────────┐ ┌─────────────────────────────────────────────────────────────┐ │
│ │ Details                    h2    │ │ Quotes taken from this document                       h2    │ │
│ │ Source    Google Drive folder    │ │ Heading: 4 Toegang                                    h3    │ │
│ │           'Noordwal demo'        │ │ │ Toegangsrechten worden elk jaar beoordeeld door de        │ │
│ │ Path      /Beleid/Informatie…    │ │ │ eigenaar van het systeem.                                 │ │
│ │ Modified  14 Mar 2025            │ │   Used by: ≠ C1 · topic Access review                       │ │
│ │ Author    Directie               │ │ Heading: 6 Back-ups                                   h3    │ │
│ │ Status    Read                   │ │ │ Back-ups worden 30 dagen bewaard.                         │ │
│ │                                  │ │   Used by: ≠ C2 · topic Backup retention                    │ │
│ │ Versions                   h2    │ │ Heading: 7 Bekendmaking en herziening                 h3    │ │
│ │ Primary of 2 versions            │ │ │ Het beleid wordt jaarlijks herzien door de directie.      │ │
│ │  v3.0 (Nextcloud)              › │ │   Used by: [27001] A.5.1 · [27001] 5.2                      │ │
│ │ · Approval date: 2 Feb 2024      │ └─────────────────────────────────────────────────────────────┘ │
│ │   against 14 Mar 2025            │ ┌─────────────────────────────────────────────────────────────┐ │
│ │ · Password length: 8 against 12  │ │ Cited by                                              h2    │ │
│ └──────────────────────────────────┘ │ ISO 9001:2015                                         h3    │ │
│                                      │  5.2  Quality policy set by management       ✓ Covered    › │ │
│                                      │ ISO/IEC 27001:2022                                    h3    │ │
│                                      │  5.2   Security policy set by top management ✓ Covered    › │ │
│                                      │  A.5.1 Policies for information security     ✓ Covered    › │ │
│                                      │ Contradictions                                        h3    │ │
│                                      │  ≠ C1 Access review interval                              › │ │
│                                      │  ≠ C2 Backup retention                                    › │ │
│                                      └─────────────────────────────────────────────────────────────┘ │
```

The tool does not keep or show the document itself, only the quotes taken from it. An unreadable or
skipped document shows its reason in place of the quotes ("Scan without a text layer. Read this one
by hand.") with the linked `read by hand` action.

### Printable report, A4 portrait

```
┌──────────────────────────────────────────────────────────────┐
│ Audit preparation report                                 h1  │
│ Noordwal Demo B.V. · scan of 21 December 2026                │
│ ISO 9001:2015 and ISO/IEC 27001:2022 (integrated system)     │
│                                                              │
│ Where you stand                                          h2  │
│ Readiness: 58 of 100. Covered share of the scope, less open  │
│ major gaps and contradictions.                               │
│ ┌──────────────────────┬─────────┬───────┬───────┬─────┬───┐ │
│ │ Standard             │ Covered │ Minor │ Major │ Ask │ … │ │
│ │ ISO 9001:2015        │ 5 of 8  │ 2     │ 1     │ 0   │   │ │
│ │ ISO/IEC 27001:2022   │ 7 of 15 │ 3     │ 1     │ 4   │   │ │
│ └──────────────────────┴─────────┴───────┴───────┴─────┴───┘ │
│ Scope: <scope note per standard, in full>                    │
│                                                              │
│ Top blockers                                             h2  │
│ 1. No internal audit carried out (9.2, both standards) …     │
│ 2. Backup retention: 30 days against 14 days (A.8.13) …      │
│                                                              │
│ Documents                                                h2  │
│ 12 seen, 9 read, 1 unreadable, 2 skipped. Table: name,       │
│ source, path, status and reason.                             │
├──────────────────────────────────────────────────────────────┤
│ Sample data: made-up documents, fixed example answers.       │
│ No text of the standard; subset only, not a full assessment. │
└──────────────────────────────────────────────────────────────┘
                     — page break —
┌──────────────────────────────────────────────────────────────┐
│ ISO/IEC 27001:2022                                       h2  │
│ 15 of 93 Annex A controls + 5 clauses in scope; not a full … │
│                                                              │
│ 9.2  Internal audits                    ⬣ Major gap · High   │
│ Proposed, not decided. Based on absence.                     │
│ Why: No audit programme or audit report was found, and …     │
│ │ Resultaten van audits: geen dit jaar.                      │
│ │ Directiebeoordeling 2025.md · Nextcloud · Heading: Inbreng │
│ Action: Plan an internal audit programme …                   │
│ ──────────────────────────────────────────────────────────── │
│ A.5.18  Access rights reviewed and removed  △ Minor gap · …  │
│ …                                                            │
│                                                              │
│ Contradictions in this standard                          h3  │
│ C1 Access review: yearly against every two years             │
│ │ quote A + document · source · anchor                       │
│ │ quote B + document · source · anchor                       │
│                                                              │
│ Interview plan                                           h3  │
│ IT: 1. Which systems log logins and changes … (A.8.15)       │
├──────────────────────────────────────────────────────────────┤
│ Sample data: made-up documents, fixed example answers.       │
│ No text of the standard; subset only, not a full assessment. │
└──────────────────────────────────────────────────────────────┘
```

On screen the report is the same document in a single 800 px column with a `Print` button and the
export link above it.

## 5. Accessibility and keyboard

Target: WCAG 2.2 AA.

- Landmarks: `div role="note"` for the banner (first in the DOM, labelled "Data notice"), `header`,
  `nav aria-label="Primary"`, `nav aria-label="Analysis"`, `nav aria-label="Breadcrumb"` (an `ol`),
  `main` (one per page, `tabindex="-1"`), `footer`. The view switch is a `nav aria-label="View"`.
- Headings: exactly one `h1` per view; sections `h2`; cards and groups `h3`. No skipped levels.
  Tiles are not headings.
- Focus order follows the DOM: skip link, banner, top bar, sub-navigation or breadcrumb, `h1`,
  content top to bottom and left to right, footer. No positive `tabindex`.
- Skip link: first focusable element, targets `#main`.
- Route change: `document.title` becomes "<view title> · <display name>", focus moves to the `h1`
  (`tabindex="-1"`), and a polite live region announces the view title. Filter change: focus stays on
  the chip; the live region announces "List updated".
- Keyboard: everything is a link, a button or a native form control; no custom widgets, no roving
  tabindex, no ARIA tabs (the sub-navigation and list switches are links to routes). The `Menu` at S
  is a native `details`. There are no single-key shortcuts in this version (see section 8).
- Tables: `caption` (visually present, holds the scope note or the filter in words), `th scope="col"`
  for headers, `th scope="row"` for the cell that names the record. Sorting is not offered (the API
  orders), so no `aria-sort`.
- Icons are `aria-hidden`; the label next to them carries the meaning. Where a label is hidden to
  save width (priority at S), a visually hidden text remains.
- Status messages (decision recorded, action saved, load failed) use `role="status"`; errors that
  block (sign-in failure) use `role="alert"`.
- Forms: visible `label` for every field; the decision buttons are a `fieldset` with a `legend`.
- Reduced motion: under `prefers-reduced-motion: reduce` all transitions are off and scroll
  restoration is instant. There is no other motion to remove.
- Zoom and reflow: usable at 400% zoom (it is the S layout); text spacing overrides do not clip
  (no fixed heights on text containers; tiles use `min-height`).
- Language: `html lang="en"`; quotes carry their own `lang`.
- Forced colours (Windows high contrast): tiles and badges keep their 1 px border, icons use
  `currentColor`, the strip cells and meter fill get a `forced-color-adjust: auto` fallback with a
  border, so states remain distinguishable by icon and text.

## 6. Print

Only `#/report` is designed for paper; printing any other view prints that view without navigation.

- `@media print` sets the light tokens regardless of theme, white page background, `--ink` text,
  and removes the top bar, sub-navigation, breadcrumb, view switch, buttons and the screen footer.
- `@page { size: A4; margin: 18mm 16mm 16mm; }`. Body 10.5 pt, quotes 10 pt, captions 8.5 pt.
- Page breaks: each standard section starts on a new page (`break-before: page`); requirement
  blocks, quote figures, contradiction pairs and table rows use `break-inside: avoid`; headings use
  `break-after: avoid`.
- State and priority print as icon plus word; tints are dropped (`print-color-adjust: economy`), the
  strip is replaced by the counts table.
- Every quote prints with document name, source, path and anchor. Links print as text; no URLs are
  appended.
- Header on every page: workspace, standards, scan date, and "Prepared for review; not a
  certification decision". Footer on every page: the data notice ("Sample data · …" when
  `data_origin` is `sample`) and "No text of the standards is shown or used; clause numbers and our
  own questions only. Scope is a subset, not a full assessment." The page number comes from an
  `@page` margin box (`counter(page)`), which browsers without margin boxes skip.
- Mechanism: the report body sits in a `table role="presentation"`; its `thead` and `tfoot` hold
  the header and footer, which browsers repeat on every printed page while keeping the text clear
  of them. Fixed-position blocks were tried first, as the simpler option: they repeat too, but
  they print on top of the text, and with negative offsets they land on the neighbouring page.
  On screen `thead` and `tfoot` are hidden (the banner and the page footer say the same).
- Check: a browser test prints the report to PDF and asserts that each page's text contains both
  footer lines and that each standard's heading is the first heading on its page.

## 7. Empty and edge states

| Situation | What the screen shows |
| --- | --- |
| Sample data | The banner, on every view and every printed page. It is in the static HTML so it shows before the first API response, and its text is replaced by `data_notice` once loaded. It cannot be dismissed |
| Real scan data on the demo instance | The same banner with the synthetic-data notice from the API. The banner is removed only when the API sends no notice (not in the demo) |
| Before the first scan | Dashboard `h1` and one card: "No scan yet", the configured sources with their check result and read-only check, and the primary button `Start scan`. No tiles, no zeros. Analysis and report views show "Nothing to show before the first scan" with a link to the dashboard |
| Scan running | Dashboard status line "Scan running since 21:40" with `role="status"`; tiles of the previous scan stay, marked "from the scan of <date>"; the scan status is polled every 2 s, and the scan panel lists the findings of each triaged chapter, marked provisional (section 14). `Start scan` is disabled with the reason as visible text |
| Scan partial or failed | A status card above the tiles: the state in words and the failed-call count from the API; tiles show what was computed. Not a toast |
| Source unreachable (`check_ok` false) | Dashboard sources line turns into a card with the alert icon: "<source label> could not be reached at the last check", the reason from the API, and "figures below are from the scan of <date>". The sources list shows the same per source |
| Account could write (`can_write` true) | Warning on the sources line and in the sources list: "This account could write: check the share." The tool still never writes |
| Unreadable or skipped documents | Counted in the Documents tile sub-line; the document list filters on status; each record shows the reason and the `read by hand` action. Requirements based on absence say how many documents were searched and how many could not be read |
| No contradictions | The tile shows 0 with the neutral tone and still links to the list; the list shows "No contradictions found between the documents that were read. That is not proof that there are none." |
| No open gaps of a kind | Tile shows 0, neutral tone; the filtered list shows "Nothing in this state" and a link that clears the filter |
| No interview questions for a role | The role chip is not shown (roles come from the API); an unknown `role` in the URL shows the empty state |
| Nothing awaiting decision | Tile 0, neutral; list: "Every requirement in scope has a decision." |
| Requirement without quotes | The absence text and the searched / unreadable counts; never an empty evidence box |
| Unknown key or route | "Not found" inside the frame, with links to the dashboard and to the parent list |
| Load failed, or the API is unreachable | "The overview could not be loaded." with a `Try again` button; the banner and frame stay |
| Signed in without access, signed out | As today: the "No access" card and the sign-in form, inside the frame, with the banner |
| A standard with nothing in scope | Its coverage tile shows the scope note and "Nothing in scope", no strip |
| Long names | Wrap; never truncate document names, anchors, clause labels or quotes. `overflow-wrap: anywhere` on paths |

## 8. Rationale

### Why this serves "log in, see where you stand, one click deeper"

- The first view after sign-in is the answer, not a menu: one score, coverage for each standard side
  by side, the counts of what is open, and the three to five things that matter most. A director can
  stop there.
- Every figure is a door. A tile is a link to the list that the figure counts, already filtered, so
  the number on the tile and the rows in the list are visibly the same thing. One click.
- Every row is a door to the evidence. A requirement record shows the quote with document and
  anchor without another click; the document record shows what else leans on that document, which is
  what an integrated system needs (one management review serving both standards).
- The three levels match the owner's three words (dashboard, analysis, reporting and detail) and
  the three kinds of screen (figures, lists, records), so there is one way to do each thing.
- Filters live in the URL, so any state of any list can be sent to a colleague and Back always
  works.
- Two standards are shown as two equal tiles and one shared work queue with a standard tag, because
  the work (documents, interviews, decisions) is shared even though the scoring is per standard.
- Auditor and director get the same facts in a different order, so a number discussed in the board
  room is the number the auditor sees.

### Deliberately left out

- Charts beyond the meter and the strip, trends, deltas, "since last scan": there is one scan;
  comparison is a later phase.
- Colour thresholds on the readiness score (red, amber, green): there is no calibrated threshold, and
  the tool should not pretend to one. The formula in words is shown instead.
- A left sidebar: three primary destinations do not need one, and it costs width at 768 px.
- Search, client-side sorting, column pickers, saved filters, pagination: the API orders; the demo
  lists are short; exact-value filter chips cover the questions asked.
- Single-key shortcuts (`g d` and similar): they need a way to turn them off to meet WCAG 2.1.4, and
  with three destinations the gain is small.
- A theme toggle: the system setting decides.
- Role-based access: the view switch is a preference. Permissions belong to the platform phase.
- Per-user dashboard configuration, drag-and-drop, hiding tiles.
- Showing document contents or a viewer: the tool keeps quotes and anchors, not files.
- Any text of a standard: clause numbers and our own labels only.
- Dutch interface text: the catalog is ready for it, the demo is English.
- Modals, toasts, tooltips that carry information, carousels, skeleton loaders (a single "Loading…"
  is enough at this payload size).
- PDF generation in the tool: the browser prints the report.

## 9. Implementation notes

Mapping to the constraints of `web/`.

- No framework, no new runtime dependency. TypeScript and esbuild as now. All data from one
  `GET /v1/overview` call through the generated client, held in memory for the session; writes go
  through the same client and are followed by a fresh `GET`.
- No logic in the screen. Allowed: route, look up by id or key, filter a list on an exact field
  value, format a date or number for display. Not allowed: counting, summing, sorting, ranking,
  choosing a tone, deciding a default state. Wherever this design shows a number, the API sends it;
  where the API sends none, the screen shows none.
- Content Security Policy (`style-src 'self'`, no inline script or style): no `style` attributes, no
  `element.style`, no `innerHTML`. Every visual variant is a class or a `data-` attribute selected
  in `styles.css` (for example `data-tone="major"`, `data-state="minor"`, `data-view="director"` on
  `body`). SVG geometry uses presentation attributes (`width`, `x`, `viewBox`, `d`), which the policy
  allows; SVG colours come from classes (`fill: var(--st-major-solid)`).
- Files:
  - `dom.ts`: the existing `h()` plus `s()` (the same for the SVG namespace) and `vh(text)` for
    visually hidden text.
  - `router.ts`: parses `location.hash` into `{ path: string[], params: URLSearchParams }`, exposes
    `href(viewId, params)` (the only place that builds internal URLs; it carries `view`), listens to
    `hashchange`, keeps a scroll and focus-key map per history entry, replaces history for redirects
    and filter changes.
  - Icons live in `dom.ts`: path data for the state, priority, contradiction, document, interview
    and decision glyphs (16 px grid, 1.5 px stroke, `currentColor`).
  - `view-dashboard.ts`, `view-analysis.ts` (landscape, triage, interviews and gaps),
    `view-records.ts` (requirement, document, contradiction, topic), `view-report.ts`, and
    `components.ts` (badge, quote, tables, chips, breadcrumb, text filter, awaiting navigation).
    All files sit directly in `web/src`, because `check-calls.mjs` scans that folder only.
  - `main.ts`: session handling as now, the frame, and the route-to-view switch.
- A view is a function `(overview, params) => HTMLElement`. The router calls
  `main.replaceChildren(view)`; there is no diffing. Lists at demo size render in well under a frame.
- Lookups: build `Map`s once per payload (requirements by key, documents by id, contradictions by
  id, topics by key, standards by pack id). These are lookups, not derivations.
- Tiles: render from `dashboard.tiles` in API order with the API's labels; `readiness` and
  `coverage:<pack>` go to their own block. A tile id the screen does not know still shows.
- Strings: everything visible goes in `web/src/strings.ts`. New groups: `nav`, `views` (title and
  intro per view id), `tiles` (per tile id: `auditor` and `director` label, sub-line templates as
  functions taking API values), `targets` (the "Open …" names), `filters`, `empty`, `report`,
  `status`. The display name never appears in the catalog; it comes from the payload.
- `index.html`: add the primary `nav`, the view switch and the `Menu` disclosure containers and a
  polite live region; the banner stays static in the HTML. `document.title` is set per view from
  the payload's `display_name`.
- CSS: one `styles.css`, tokens first, then base, layout, components, views, print. Three
  breakpoints as in the grid table (`min-width: 640px`, `min-width: 1100px`), mobile first.
- Checks to add to `verify.sh` when the screens are built: the click-count test for the eight core
  actions from `#/dashboard`; no horizontal scroll at 390, 768 and 1280 on every route; the banner
  present on every route; an automated accessibility pass per route in both themes; the print test
  from section 6; a source check that `web/src` contains no `.style`, `innerHTML`, `.sort(` or `.reduce(`.

## 10. What the design needs from the API beyond the planned payload

1. `dashboard.tiles[]` as a list with a stable `id`, `value`, optional `of` (denominator), `parts[]`
   (`key`, `value`) for the sub-line, `tone` (`major`, `minor`, `ask`, `covered`, `neutral`) and
   `target` as `{ view, params }` using the view ids in the route table.
2. `dashboard.blockers[]` with `rank`, `title`, `reason`, `tone`, `target` and the requirement keys
   or standards it touches.
3. Per standard: a short name for the tag (`9001`, `27001`), counts by state, and the strip as an
   ordered list of `{ key, state }` in display order.
4. Totals by state across all standards (for the triage chips when no standard is selected).
5. On each requirement: `key`, `pack`, and `related_keys` (the same subject in the other standard,
   for example clause 9.2), plus the keys of other requirements citing the same documents.
6. On each document: `path`, the source label, `cited_by` (requirement keys), `contradiction_ids`,
   `topic_keys`, and its quotes grouped by anchor (or a flat quote list with what uses each quote).
7. On each contradiction: requirement keys (not bare clauses) and the linked action id.
8. On each action and question: the requirement `key` and `pack`, so rows can link and filter by
   standard; per role the count of open questions.
9. `scan` and `dashboard` nullable for the state before the first scan; per source a `checked_at`
   and a reason when `check_ok` is false.
10. Write operations and their links: start a scan, record a decision (state, note), undo it, change
    an action (text, status). The controls are hidden while these are absent.
11. Readiness: `score`, `formula` (words) and `components[]` (`label`, `value`), with no band or
    colour.
12. The awaiting-decision list as requirement keys, and `quote.lang` if documents are not all Dutch.

Status on 2026-12-22: items 1 to 8, 11 and 12 are in the API, and so are the decision and action
writes of item 10. Still open: starting a scan from the screen (item 10), a nullable `scan` and
`dashboard` for the state before the first scan, and `checked_at` with a reason per source (item 9).

## 11. As built

What the screens in `web/` do differently from the first draft above, after an independent review.

- One vocabulary for both roles. The director view changes order and emphasis only.
- The readiness tile leads with "n of m requirements ready" and the verdict, takes the major tone
  while a major gap is open, and states how many requirements the auditor has confirmed. The 0 to
  100 score stays as the meter with its number written beside it; it never stands alone.
- Open-work tiles are four per row at 1280, two per row at 768 and one per row at 390, so no label
  wraps inside a word.
- A decision is a radio group with a note and an explicit `Save decision` button; `Back to the
  proposal` undoes it. Contradictions get the same form (confirmed, dismissed, open). After a save
  the focus returns to the button that was used and the result is announced in the live region.
- Requirement and contradiction records carry `Previous` and `Next awaiting decision` links, in
  the order of the API's awaiting list.
- "Awaiting a decision" is a filter on the triage table, not a third list under Interviews and
  gaps, which holds actions and interview questions.
- Quotes show document, source, path and anchor. On the document record itself they show the
  anchor only, because source, path and text hash are in the details beside them, with the line
  "Evidence is the source document. Open it at <path> and check the quote."
- Documents that were not changed in the year before the scan carry a quiet "Review due" tag.
- At narrow widths a record shows state and evidence first and the decision form after it.
- The report's state table has one column per standard and one row per state, so it fits 390 px.
- The dashboard opens with a one-line strip: requirements ready, the verdict, major gaps open and
  confirmed by the auditor. Open-work tiles sit in two labelled rows: gaps (major, minor, unclear,
  contradictions) and to do (interviews, awaiting a decision, actions, documents); two per row at
  390. A coverage card says how many of its covered requirements another document contradicts.
- A requirement with a linked contradiction shows the two contradicting quotes inside its
  evidence, on the record and in the report.
- Triage filters are one toolbar of segmented groups from 640 px and a "Filters" disclosure below
  it. The Standard column is left out when one standard is selected. Priority "none" shows as a
  dash. Below 640 px a requirement row is a stacked card with state, priority in words and
  decision status; explicit table roles keep the semantics.
- The awaiting navigation shows the position ("8 of 32": the place in the API's list and the API's
  total). The document record has details and "Cited by" in one column and the quotes in the other.
- Each role has a printable interview sheet at `#/sheet/<role>`, with room to write per question.
- The report has a contents list with in-page links, one export button (the top bar's), and a
  one-line running header. Below 640 px the sample-data banner uses a shorter sentence.
- Still open: marking landscape topics that are tied to a gap needs a field from the API (the
  requirement keys per topic); today a topic card shows only its open contradictions.
- Not built, because the API does not offer it yet: the start-scan button, the state before the
  first scan, polling during a scan, and the unreachable-source reason.


## 12. Overview, audit and organisation style (2026-12-22)

After the owner's first sign-in: a first screen before the dashboard, a place for the audit, a look
per organisation, and the SaaS header. Design pass with the Fable model (mockups in the experiment
folder), independent critique by a second model, then built.

- **Overview** (`#/overview`, the landing page). One hero with the organisation's verdict (icon and
  word, never colour alone) and the readiness statement, a tag "Readiness check · scope is a subset ·
  not a certification", a button to the dashboard and, when planned, the audit date. One card per
  standard: verdict, the strip with its legend, covered / decided by a person / confirmed by the
  auditor, and the conditions: failing ones first, each a link to exactly its list; then the ones
  that hold; minor gaps as "allowed". A condition that holds only because the auditor has not looked
  yet says so instead of a tick. "How this is decided" shows the rule per standard and the rule text
  from the API. The rule itself: [readiness rule](../reference/glance-rule.md).
- **Audit** (`#/audit`, in the main navigation). The plan (date with days to go, auditor and firm,
  scope, who changed it last), editable by owner and consultant; report, export and audit log (owner
  and auditor); per standard the auditor's confirmed, disputed, outdated and not yet reviewed
  counts, each a link to its list.
- **Header.** The organisation's logo and display name top left with the product name small beneath;
  nav Overview · Dashboard · Analysis · Report · Audit; the auditor/director switch; a profile button
  (initials and a caret) that opens a disclosure panel: name, e-mail, role with what it may do,
  organisations (only with more than one), new organisation, members, organisation style, audit log,
  sign-out. Escape and an outside click or focus leaving close it. Below 640 px the panel is a sheet
  under the header with a scrim, and the view switch moves into it.
- **Organisation style** (`#/style`, owner). Display name, logo (both backgrounds shown), primary
  colour with a live contrast table per theme from the API's own check, a derived or own dark
  colour, a light and dark preview. Save stays focusable but refuses while a pair fails.
- **Applying the colour.** The page sets `--org-accent`, `--org-accent-ink` and their dark twins on
  `:root` through the CSSOM (the CSP allows no inline styles) and `data-org-style`; the stylesheet maps
  them onto `--accent`, `--accent-ink` and a derived `--selected`. Status colours never change.

## 13. Demo polish (2026-12-23)

- **View switch** `Detail | Summary` instead of `Auditor | Director` (section 2): the role names
  clashed with the Auditor role. Old links with `view=auditor` or `view=director` still work.
- **Sources panel** on the overview and the dashboard (`web/src/view-sources.ts`): one row per source
  with its kind (Nextcloud, Google Drive), `connected` or `not reached at the last scan` (or `not
  checked yet` before the first scan), `read-only` (or a warning when the account could write), the
  number of files seen with read and not read, and the time of the last scan. Connector labels no
  longer show a cluster-internal Nextcloud host or a Drive folder id
  ([connectors](../reference/connectors.md)).
- **First run.** On a scanning instance, an organisation without a scan sees three steps on the
  overview instead of empty verdicts: connect a source (done when the instance has sources), run the
  first scan (the button, then live progress), read the overview. The sources panel and the audit
  block stand beside it. After the scan the normal overview replaces it.
- **Organisation style in what leaves the app.** The report and the interview sheets start with the
  organisation's logo and name over a rule in its colour; headings and table heads use that colour,
  also in print (the print block lets the organisation's light colour win). The xlsx export colours
  each sheet's header row with it, names the organisation in the Scan sheet and in every printed
  page header, and places a PNG or JPEG logo beside the scan facts (an SVG logo is not placed: a
  workbook needs a raster image and the image has no rasteriser).

## 14. Findings per chapter during a scan (2026-12-30)

- **Where.** In the scan panel on the dashboard, under the steps, only while a scan runs. One row per
  chapter: a triaged chapter opens to its findings with their quotes; the others say how many
  requirements wait. An opened chapter stays open, and keeps the focus, when the panel is drawn again.
- **Provisional.** The heading carries a "Provisional" pill. The findings show the proposed state only: no
  priority, no decision controls and no link to the requirement's page, which still shows the last
  finished scan.
- **Figures.** The overview and the dashboard keep the last finished scan's figures and say so in one line.
  They change once, when the scan ends.
- **Screen readers.** A new chapter is announced in one sentence; the list itself is not read out again.
