---
status: current
last_reviewed: 2026-12-23
---

# Product site

A static product site in `site/`: Dutch first (`site/index.html`), English second
(`site/en/index.html`), one stylesheet and a favicon. It says what the tool does for an ISO/IEC 27001
and ISO 9001 audit, how it works in three steps, why it is different, what it is not, the privacy and
hosting plan (stated as a plan, not a promise), the one offer (an audit-prep scan, price on request)
and a contact address as a `mailto:` link.

## Rules the pages keep

- **No product name in the files.** Every place the name appears holds `{{DISPLAY_NAME}}`; the API
  fills it in from `DISPLAY_NAME` when it serves the page, like the app's `index.html`.
- **Nothing leaves the page.** No scripts, no forms, no cookies, no analytics, no fonts or images from
  elsewhere; every link is relative or `mailto:`. `tests/test_site.py` checks this.
- **No text of a standard.** Standard names and clause numbers only, with our own wording, as in the
  [norm packs](norm-packs.md).
- `noindex, nofollow`, and the same look as the app (tokens from `web/src/styles.css`, light and
  dark, 390 px and wider).

## Where it is served

The API serves it at `/site/` and `/site/en/` (`SITE_DIR`, see [configuration](configuration.md)).
In the cluster the login proxy sits in front of every path, so the site is **behind the same login
as the app** and not public. Making it public (for example on its own domain) waits for the owner's
explicit yes; until then nothing in DNS or Cloudflare points at it.
