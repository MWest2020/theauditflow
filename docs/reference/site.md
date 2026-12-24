---
status: current
last_reviewed: 2026-12-24
---

# Product site

A static product site in `site/`: six pages in Dutch and the same six in English, one stylesheet, a
favicon, two self-hosted font families in `site/fonts/` and app screenshots in `site/img/`.

| Dutch | English | Content |
|---|---|---|
| `/site/` | `/site/en/` | The promise, one real contradiction from the sample as proof, the three steps in one line, the demo button, who it is for, links to the other pages |
| `bewijs/` | `en/proof/` | Where it starts (the file pile), three findings to switch between, the app screenshot, how it works with the decision demo (`#zelf-beslissen`, `#decide`) |
| `wat-je-krijgt/` | `en/what-you-get/` | Page 1 of the summary with arrows into appendices B and C, the list of appendices, how it differs from typical tools |
| `prijs/` | `en/pricing/` | The owner's four ways (open source, SaaS with own key, SaaS with consultancy, SaaS with model use included) with his first proposal of amounts, labelled "indicative, not yet decided"; what the price depends on; the audit-prep scan and contact (`#contact`); twelve buyer questions (`#vragen`, `#questions`) |
| `vertrouwen/` | `en/trust/` | The four pledges, privacy now and plan (`#privacy`), the language model and where the text goes (`#model`), what we keep and deletion (`#bewaren`, `#kept`), what it is not |
| `open-source/` | `en/open-source/` | Licence, repository (as text), what you need to run it yourself, what is not built yet |

The single page of 22 December was split on the owner's brief of 23 December
([site and pricing brief](../how-to/site-and-pricing-brief.md)). Its anchors still work: a link to
`/site/#prijs` (or any old section id) shows a note at the top of Home with a link to the page the
section moved to. The note is shown by CSS `:target`; there is no script.

### How the pages are made

The body of each page is a fragment in `site-src/<lang>/`; `scripts/build_site.py` adds the shared
head, header (menu with the current page marked, language switch to the same page in the other
language, demo button) and footer, and writes `site/**/index.html`. Edit the fragment, then run
`uv run python scripts/build_site.py`; a test fails when a built page is out of date.

### Placeholders the API fills in

| In the files | From | Default |
|---|---|---|
| `{{DISPLAY_NAME}}` | `DISPLAY_NAME` | the provisional name |
| `{{CONTACT_EMAIL}}` | `SITE_CONTACT_EMAIL` | the owner's current address; every mailto link and the visible address use it, so moving to `hallo@` on the product domain is one line |
| `{{SOURCE_REPO}}` | `SITE_SOURCE_REPO` | the public repository, shown as text on the open-source page |

### Anchors on a cold load

Opening `/site/#prijs` on a cold load landed on the proof section instead of the price (23 Dec);
a click in the menu was fine. It did not reproduce in headless Chromium or WebKit. The likely cause
was `scroll-behavior: smooth` on the page: the animated jump to the anchor ran while fonts and a lazy
image were still loading and could stop short. Smooth scrolling is gone, pages are short, and the
sticky header is cleared with `scroll-padding-top`. Checked on 24 Dec in Chromium and WebKit at 390
and 1280 px with a slowed network: every anchor tested lands just under the header.

### The December 2026 design

The style was chosen by a judge panel on 22 December. Three designs were built (story-led around
the printed summary, product-led around a clickable demo, trust-led around the evidence). Two
independent reviewers, each playing an SME director three months before an ISO 27001 audit, scored
them. The trust-led design won and took over the summary page and file pile of the first and the
decision demo of the second. Three other style flavours of the home page (business, dark with the
lantern, editorial) are previews in `design/site-styles-2026-12/`, for the owner to choose from;
the live style is unchanged.

## Rules the pages keep

- **No product name in the files.** Every place the name appears holds `{{DISPLAY_NAME}}`; the API
  fills it in from `DISPLAY_NAME` when it serves the page, like the app's `index.html`.
- **Nothing leaves the page.** No scripts, no forms, no cookies, no analytics, no fonts or images from
  elsewhere; every link is relative or `mailto:`. Interaction is HTML and CSS only (radio buttons,
  `<details>`, `:target`). `tests/test_site.py` checks this, and that every link, anchor (also into
  another page) and font on every page resolves.
- **Assets.** The API serves only `.css`, `.svg`, `.woff2` and `.webp` under `/site/`. The fonts are
  Newsreader and IBM Plex Sans (SIL Open Font License 1.1, licence files next to them, latin subset
  from Fontsource). The screenshot is the running app in sample mode, cropped below the app header
  so the product name is not baked into the image.
- **Quotes are real.** Every quote from a document on the site occurs word for word in the synthetic
  set (`eval/demo/documents/text/`); Noordwal Demo B.V. is fictitious and the page says so.
- **No text of a standard.** Standard names and clause numbers only, with our own wording, as in the
  [norm packs](norm-packs.md).
- `noindex, nofollow`; light and dark; 390 px and wider; the app's state colours, each paired with a
  shape. Checked with axe-core (WCAG 2 AA, no violations) on all twelve pages at 390 and 1280 px in both
  themes, with every question opened (24 Dec).

## Where it is served

The API serves every `index.html` under `SITE_DIR` at its folder path (`/site/`, `/site/prijs/`,
`/site/en/pricing/`; without the slash it redirects), see [configuration](configuration.md).
In the cluster the login proxy sits in front of every path, so the site is **behind the same login
as the app** and not public. Making it public (for example on its own domain) waits for the owner's
explicit yes; until then nothing in DNS or Cloudflare points at it.
