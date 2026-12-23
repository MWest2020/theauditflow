---
status: current
last_reviewed: 2026-12-23
---

# Product site

A static product site in `site/`: Dutch first (`site/index.html`), English second
(`site/en/index.html`), one stylesheet, a favicon, two self-hosted font families in `site/fonts/`
and one app screenshot in `site/img/`. The home page opens with the director's question ("are we in
good shape?") and one real contradiction from the sample, then: the problem, the evidence (three
findings to switch between, and the same contradiction as a screenshot of the app), how it works in
three steps with a small decision demo (the owner decides, then the auditor), what you get (page 1 of
the summary with arrows into appendices B and C), who it is for and how it differs from typical tools,
what it is not with the privacy and hosting plan (stated as a plan, not a promise), and the one offer
(an audit-prep scan, price on request) with a short FAQ and a contact address as a `mailto:` link.

The December 2026 version was chosen by a judge panel. Three designs were built (story-led around the
printed summary, product-led around a clickable demo, trust-led around the evidence). Two independent
reviewers, each playing an SME director three months before an ISO 27001 audit, scored them.
The trust-led design won and took over the summary page and file pile of the first and the decision
demo of the second.

## Rules the pages keep

- **No product name in the files.** Every place the name appears holds `{{DISPLAY_NAME}}`; the API
  fills it in from `DISPLAY_NAME` when it serves the page, like the app's `index.html`.
- **Nothing leaves the page.** No scripts, no forms, no cookies, no analytics, no fonts or images from
  elsewhere; every link is relative or `mailto:`. Interaction is HTML and CSS only (radio buttons,
  `<details>`, `:target`). `tests/test_site.py` checks this, and that every link, anchor and font
  on both pages resolves.
- **Assets.** The API serves only `.css`, `.svg`, `.woff2` and `.webp` under `/site/`. The fonts are
  Newsreader and IBM Plex Sans (SIL Open Font License 1.1, licence files next to them, latin subset
  from Fontsource). The screenshot is the running app in sample mode, cropped below the app header
  so the product name is not baked into the image.
- **Quotes are real.** Every quote from a document on the site occurs word for word in the synthetic
  set (`eval/demo/documents/text/`); Noordwal Demo B.V. is fictitious and the page says so.
- **No text of a standard.** Standard names and clause numbers only, with our own wording, as in the
  [norm packs](norm-packs.md).
- `noindex, nofollow`; light and dark; 390 px and wider; the app's state colours, each paired with a
  shape. Checked with axe-core (WCAG 2 AA, no violations) at 390 and 1280 px in both themes.

## Where it is served

The API serves it at `/site/` and `/site/en/` (`SITE_DIR`, see [configuration](configuration.md)).
In the cluster the login proxy sits in front of every path, so the site is **behind the same login
as the app** and not public. Making it public (for example on its own domain) waits for the owner's
explicit yes; until then nothing in DNS or Cloudflare points at it.
