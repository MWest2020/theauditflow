# Site style previews, December 2026

Static previews of the Dutch home page in three style flavours, next to the current style, so a
direction can be chosen. These are previews, not the live style: the live site is `site/` and its
stylesheet is `site/site.css`.

**Rejected.** On 24 December the owner rejected the current style and all three variants as
unfinished; the site got one new style that day (see [the site reference](../../docs/reference/site.md)).
The files stay as a record. `00-current.html` links the live stylesheet, so it now renders the old
markup in the new style; the screenshots in `png/` show the old look. The IBM Plex and Newsreader 500 font files the
variants load were removed from `site/fonts/` with the new style, so the variants fall back to
system fonts; the screenshots are the record of how they looked. Nothing here is linked from the
site, and every page carries `noindex, nofollow`.

| File | What it is |
|---|---|
| `00-current.html` | The home page of 23 December. It links the live `../../site/site.css`, so it no longer shows its own look (see `png/00-current-*.png`). |
| `01-business.html`, `01-business.css` | Business and clean: white, IBM Plex Sans only, one cobalt accent, thin rules. |
| `02-dark.html`, `02-dark.css` | Dark: night-blue ground, a lantern drawn as inline SVG, its warm light as the accent. |
| `03-editorial.html`, `03-editorial.css` | Editorial: masthead, rules and columns, Newsreader, ink only; the finding is set as a quoted passage. |

All four show the same content in the same order as `site/index.html` (without the hidden "moved"
notes). The three new variants share one HTML structure and differ only in their stylesheet, plus
the lantern in `02-dark.html`.

## Rendering

The pages contain the placeholders `{{DISPLAY_NAME}}` and `{{CONTACT_EMAIL}}`, which are filled in
at render time, as in the site template. Fonts load from `../../site/fonts/`, and links to the
other pages point into `../../site/`, so render them with the repository layout intact. There are
no scripts, no external assets and no raster images.

The current page follows the system colour scheme (it has a dark variant in `site.css`); the three
previews each have one fixed look.

## Screenshots

`png/<name>-390.png` and `png/<name>-1280.png`: full-page renders with the provisional name filled
in, made on 2026-12-24 with Chromium. axe-core (WCAG 2 AA) found no violations in the three new
variants at 390 and 1280 px.
