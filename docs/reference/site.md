---
status: current
last_reviewed: 2027-01-02
---

# Product site

A static product site in `site/`: seven pages in Dutch and the same seven in English, one stylesheet, a
favicon, three self-hosted font families in `site/fonts/` and app screenshots in `site/img/`.

| Dutch | English | Content |
|---|---|---|
| `/site/` | `/site/en/` | The promise, one real contradiction from the sample as proof, the three steps in one line, the demo button, the dashboard of the app, any standard as a pack (`#normen`, `#standards`: what starter packs are, then ISO 9001, ISO/IEC 27001 and NEN 7510 first, the other tested packs and the planned ones below), who it is for, links to the other pages |
| `bewijs/` | `en/proof/` | Where it starts (the file pile), three findings to switch between, an app screenshot of the list and of a contradiction, how it works (the three steps as one flow) with the decision demo (`#zelf-beslissen`, `#decide`) |
| `normen/` | `en/standards/` | How the standard packs work (one question per clause in our own words, grouped per chapter or theme; the model looks for evidence per question; never the text of the standard: the licensed copy stays next to it and the auditor judges against the real standard, `#werking`, `#how`), the status table per pack generated in the build from the packs and the evaluation reports (`{{PACK_STATUS}}`, `theauditflow.pack_status`; `#stand`, `#status`), what a customer may load (own criteria; not the text of an ISO or NEN standard; own questions per clause planned; `#eigen`, `#own`) and the internal auditor (`#intern`, `#internal`) |
| `wat-je-krijgt/` | `en/what-you-get/` | What exists today (the printable report in the app and the xlsx workbook), then the planned four-page summary as a design: page 1 with arrows into appendices B and C, the list of appendices, how it differs from typical tools |
| `prijs/` | `en/pricing/` | One price per offer (decided by the owner on 25 December), the launch offer once under the head, two cards on the difference between the scan (software) and the advice day (eight hours with a person, `#scan-of-adviesdag`, `#scan-or-advice-day`), every offer capped on tokens, not scans: three cards with the same anatomy (the audit-prep scan `#scan`, the subscriptions Audit-klaar `#maand` / `#monthly` and Plus `#plus`) and one line with what no offer includes, a table of what an allowance buys, two compact do-it-yourself options (open source, subscription with an own key, not available yet) and five smaller items (top-up, scan with an advice day, consultants, large, advice day); per offer what you get, what is not included and how long it takes; what the price depends on; fifteen buyer questions (the second: is the scan an advice day?) (`#vragen`, `#questions`); contact is the closing band (`#contact`). No price ranges anywhere on the site |
| `vertrouwen/` | `en/trust/` | The four pledges, privacy now and plan (`#privacy`), the language model and where the text goes (`#model`), what we keep and deletion (`#bewaren`, `#kept`), what it is not |
| `open-source/` | `en/open-source/` | Licence, repository (as text), what you need to run it yourself, what is not built yet |

The single page of 22 December was split on the owner's brief of 23 December
([site and pricing brief](../how-to/site-and-pricing-brief.md)). Its anchors still work: a link to
`/site/#prijs` (or any old section id) shows a note at the top of Home with a link to the page the
section moved to. The note is shown by CSS `:target`; there is no script.

### How the pages are made

The body of each page is a fragment in `site-src/<lang>/`; `scripts/build_site.py` adds the shared
head, header (menu with the current page marked, language switch to the same page in the other
language, demo button), the icon sprite, the closing band above the footer (demo mail plus a link
to the prices; on the price page it is the contact box with `id="contact"`) and the footer, fills in `{{DIAGRAM:name}}` with an inline SVG diagram
(defined once in the script for both languages, drawn as a row for wide and as a column for narrow
screens), and writes `site/**/index.html`. Edit the fragment, then run
`uv run python scripts/build_site.py`; a test fails when a built page is out of date.

### Placeholders the API fills in

| In the files | From | Default |
|---|---|---|
| `{{DISPLAY_NAME}}` | `DISPLAY_NAME` | the provisional name |
| `{{CONTACT_EMAIL}}` | `SITE_CONTACT_EMAIL` | the owner's current address; every mailto link and the visible address use it, so moving to `hallo@` on the product domain is one line |
| `{{SOURCE_REPO}}` | `SITE_SOURCE_REPO` | the public repository, shown as text on the open-source page |
| `{{DOCS_URL}}` | `SITE_SOURCE_REPO` | `docs/` in that repository: the Documentation link in the menu and the footer |

### Anchors on a cold load

Opening `/site/#prijs` on a cold load landed on the proof section instead of the price (23 Dec);
a click in the menu was fine. It did not reproduce in headless Chromium or WebKit. The likely cause
was `scroll-behavior: smooth` on the page: the animated jump to the anchor ran while fonts and a lazy
image were still loading and could stop short. Smooth scrolling is gone, pages are short, and the
sticky header is cleared with `scroll-padding-top`. Checked on 24 Dec in Chromium and WebKit at 390
and 1280 px with a slowed network: every anchor tested lands just under the header.

### The live style (25 December 2026)

The owner chose on 25 December: "Stijl c met font van stijl A". `site/site.css` is preview C (warm and
human: sand and clay neutrals, a deep bottle green with terracotta as a sparing second colour, rounded
cards with layered warm shadows, inset tinted panels, the evidence sheet and the app screenshots on a clay
stage, a warm dark mode) set in preview A's typography: Newsreader (variable, roman and italic) for
headings, decks and every sentence quoted from a document, with the italic for the second line of a
heading; Geist for running text; Geist Mono for small labels and for where a quote was found; A's type
scale. It was made by transplanting, per selector, A's type declarations onto C's rules, then checked on
every page at 390 and 1280 px in light and dark. Fonts loaded by the live site: Geist, Geist Mono and
Newsreader roman and italic (SIL Open Font License 1.1, licences next to them, latin subset). The real
screenshots of the app, the two inline SVG diagrams and the icon sprite are unchanged from the style of
24 December, which this replaces.

### Style previews (24 December, for the owner to choose)

The owner asked for finished style previews to choose from. The same twelve pages, with the same
markup, are built a second time per style under `site/preview/<key>/` (`/site/preview/a/`,
`/site/preview/b/`, `/site/preview/c/`, English under `.../en/`), each with its own stylesheet
`site/styles/<key>.css` and fonts in `site/fonts/`. A thin bar at the top of a preview page
(`site/styles/preview-bar.css`) names the style and links to the same page in the other styles and in
the current one. The owner picked on 25 December (C with A's type, above). The previews stay at their paths as a
record and are not linked from the live pages; the live pages carry no preview bar. Removing them is
deleting `STYLES` in `scripts/build_site.py`, `site/styles/` and `site/preview/`.

| Key | Direction |
|---|---|
| `a` | Editorial ink and paper: warm paper, near-black ink, one deep accent, a serif for headings, rules like a well-made report |
| `b` | Swiss precision: a strict grid, Schibsted Grotesk, numbered sections hanging from a rule, cobalt as the only signal colour, graphite dark mode |
| `c` | Warm and human: sand neutrals, a deep green with a warm second colour, rounded cards with depth, a humanist sans |

Each was made by a designer pass and reviewed by two independent reviewers (Gemini through `agy`, and
a separate Claude reviewer), in rounds, on screenshots of every page at 390 and 1280 px in light and
dark; the last scores are in the owner's mail of 24 December. Fonts the previews add, all SIL Open
Font License 1.1, latin subset, with their licence next to them: Newsreader variable roman and italic
(A, now also the live site), Schibsted Grotesk (B), Bricolage Grotesque and Figtree (C). The previews were not run through axe;
the designers checked text contrast numerically (WCAG AA in both themes).

## Rules the pages keep

- **Proven only.** Every claim has a row in the [claims table](site-claims.md) with its evidence, or the
  page labels it planned or estimated, or it is a price or offer term the owner decided; a standard is named as tested only
  after its pack passed a [framework evaluation](framework-evals.md). `tests/test_site.py` fails on a
  claim sentence without an entry.
- **No product name in the files.** Every place the name appears holds `{{DISPLAY_NAME}}`; the API
  fills it in from `DISPLAY_NAME` when it serves the page, like the app's `index.html`.
- **No inline styles.** The API's content security policy (`style-src 'self'`) refuses `style="…"`
  attributes, so every style lives in `site.css` (an inline `flex` once collapsed the hero's bar).
- **Nothing leaves the page.** No scripts, no forms, no cookies, no analytics, no fonts or images from
  elsewhere; every link is relative or `mailto:`, except the Documentation links to `docs/` in the public
  repository (1 January 2027: the documentation is reachable from the app and the site). Interaction is HTML and CSS only (radio buttons,
  `<details>`, `:target`). `tests/test_site.py` checks this, and that every link, anchor (also into
  another page) and font on every page resolves.
- **Assets.** The API serves only `.css`, `.svg`, `.woff2` and `.webp` under `/site/`. The live fonts are
  Geist, Geist Mono and Newsreader roman and italic, all variable (SIL Open Font License 1.1, licence files
  next to them, latin subset from Fontsource; about 175 kB together). The screenshots are the running app in sample mode, cropped below the app header
  so the product name is not baked into the image, each in a light and a dark variant.
- **Quotes are real.** Every quote from a document on the site occurs word for word in the synthetic
  set (`eval/demo/documents/text/`). The pages call Noordwal Demo B.V. an example and do not say it is
  made up; that is a name in the sample documents, so it stays the same on every page.
- **Short, no test detail.** The owner on 25 December: what can go, goes. The pages do not recite how an
  evaluation was run (runs, thresholds, which made-up organisation a pack was tested on) or how an
  estimate was derived; that evidence stays in the [claims table](site-claims.md) and the evaluation
  reports. A standard is "tested", an estimate says "naar schatting" / "by our estimate".
- **No text of a standard.** Standard names and clause numbers only, with our own wording, as in the
  [norm packs](norm-packs.md).
- `noindex, nofollow`; light and dark; 390 px and wider; the app's state colours, each paired with a
  shape. Checked with axe-core (WCAG 2 AA, no violations) on all twelve pages at 390 and 1280 px in both
  themes, with every question opened (24 Dec; again for the live style on 25 Dec).

## Where it is served

The API serves every `index.html` under `SITE_DIR` at its folder path (`/site/`, `/site/prijs/`,
`/site/en/pricing/`; without the slash it redirects), see [configuration](configuration.md).
In the cluster the login proxy sits in front of every path, so the site is **behind the same login
as the app** and not public. Making it public (for example on its own domain) waits for the owner's
explicit yes; until then nothing in DNS or Cloudflare points at it.
