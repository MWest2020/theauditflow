"""Build the product site's pages from their sources: one shared head, header and footer per language.

    uv run python scripts/build_site.py           # write site/**/index.html from site-src/
    uv run python scripts/build_site.py --check   # fail when a page in site/ is not what the sources give

The body of each page is a fragment in `site-src/<lang>/<name>.html`. In a fragment `{{ROOT}}` is the
relative path to the site root ("", "../" or "../../"), so every link stays relative. The API fills in
`{{DISPLAY_NAME}}` and `{{CONTACT_EMAIL}}` when it serves a page; they stay as they are here.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "site-src"
OUT = ROOT / "site"


@dataclass(frozen=True)
class Page:
    key: str  # the same page in both languages
    path: str  # under the site root, "" or "prijs/"
    src: str  # fragment name in site-src/<lang>/
    nav: str  # label in the menu
    title: str
    description: str


@dataclass(frozen=True)
class Lang:
    code: str
    prefix: str  # "" for Dutch, "en/" for English
    skip: str
    home: str
    main_nav: str
    menu: str
    other_label: str  # the switch to the other language, written in that language
    demo: str
    demo_subject: str
    tagline: str
    facts: tuple[str, ...]
    pages: tuple[Page, ...]


NL = Lang(
    code="nl",
    prefix="",
    skip="Naar de inhoud",
    home="naar de startpagina",
    main_nav="Hoofdnavigatie",
    menu="Menu",
    other_label="English version",
    demo="Plan een demo",
    demo_subject="Demo%20audit-prep%20scan",
    tagline="Klaar voor de audit, geen certificaat.",
    facts=("Hulpmiddel, geen certificering", "Geen tracking, geen cookies", "Broncode onder EUPL-1.2"),
    pages=(
        Page(
            "home",
            "",
            "home",
            "Home",
            "{{DISPLAY_NAME}}: weet vóór de audit waar je staat (ISO 27001 en ISO 9001)",
            "{{DISPLAY_NAME}} leest je beleid en procedures waar ze al staan, alleen-lezen. Per eis zie je wat "
            "is vastgelegd en wat ontbreekt, met het letterlijke citaat en de vindplaats.",
        ),
        Page(
            "proof",
            "bewijs/",
            "proof",
            "Het bewijs",
            "Het bewijs: drie bevindingen en zelf beslissen · {{DISPLAY_NAME}}",
            "Drie bevindingen uit een fictief voorbeeld, elk met het letterlijke citaat en de vindplaats, "
            "en een voorbeeld waarin je zelf besluit.",
        ),
        Page(
            "package",
            "wat-je-krijgt/",
            "package",
            "Wat je krijgt",
            "Wat je krijgt: vier pagina\u2019s en de bijlagen · {{DISPLAY_NAME}}",
            "Een samenvatting van hooguit vier pagina\u2019s voor het managementoverleg, met elke bevinding "
            "herleidbaar naar haar citaat in de bijlagen.",
        ),
        Page(
            "price",
            "prijs/",
            "price",
            "Prijs",
            "Prijs: open source of als dienst · {{DISPLAY_NAME}}",
            "Zelf draaien of als dienst, met of zonder modelgebruik in de prijs. Waar de prijs van afhangt, "
            "en de vragen die je stelt voordat je ja zegt.",
        ),
        Page(
            "trust",
            "vertrouwen/",
            "trust",
            "Vertrouwen",
            "Vertrouwen: privacy, het model en wat het niet is · {{DISPLAY_NAME}}",
            "Wat nu al zo is en wat nog een plan is: alleen-lezen, EU, het taalmodel, wat we bewaren, "
            "en wat het product niet is.",
        ),
        Page(
            "open",
            "open-source/",
            "open-source",
            "Open source",
            "Open source: de broncode en zelf draaien · {{DISPLAY_NAME}}",
            "De broncode staat onder de EUPL-1.2. Wat je nodig hebt om het zelf te draaien, en wat nog niet kan.",
        ),
    ),
)

EN = Lang(
    code="en",
    prefix="en/",
    skip="Skip to content",
    home="to the home page",
    main_nav="Main navigation",
    menu="Menu",
    other_label="Nederlandse versie",
    demo="Book a demo",
    demo_subject="Demo%20audit-prep%20scan",
    tagline="Audit-ready, not a certificate.",
    facts=("A finding aid, not certification", "No tracking, no cookies", "Source code under EUPL-1.2"),
    pages=(
        Page(
            "home",
            "en/",
            "home",
            "Home",
            "{{DISPLAY_NAME}}: know where you stand before the audit (ISO 27001 and ISO 9001)",
            "{{DISPLAY_NAME}} reads your policies and procedures where they already live, read-only. For each "
            "requirement you see what is documented and what is missing, with the exact quote and where it was found.",
        ),
        Page(
            "proof",
            "en/proof/",
            "proof",
            "The proof",
            "The proof: three findings and deciding yourself · {{DISPLAY_NAME}}",
            "Three findings from a fictional example, each with the exact quote and where it was found, "
            "and an example in which you decide.",
        ),
        Page(
            "package",
            "en/what-you-get/",
            "package",
            "What you get",
            "What you get: four pages and the appendices · {{DISPLAY_NAME}}",
            "A summary of at most four pages for the management meeting, every finding traceable to its "
            "quote in the appendices.",
        ),
        Page(
            "price",
            "en/pricing/",
            "price",
            "Pricing",
            "Price: open source or as a service · {{DISPLAY_NAME}}",
            "Run it yourself or as a service, with or without model use in the price. What the price depends "
            "on, and the questions to ask before you say yes.",
        ),
        Page(
            "trust",
            "en/trust/",
            "trust",
            "Trust",
            "Trust: privacy, the model and what it is not · {{DISPLAY_NAME}}",
            "What is already true and what is still a plan: read-only, the EU, the language model, what we "
            "keep, and what the product is not.",
        ),
        Page(
            "open",
            "en/open-source/",
            "open-source",
            "Open source",
            "Open source: the code and running it yourself · {{DISPLAY_NAME}}",
            "The source code is under the EUPL-1.2. What you need to run it yourself, and what is not possible yet.",
        ),
    ),
)

LANGS = (NL, EN)
FONTS = (
    "newsreader/newsreader-latin-500-normal.woff2",
    "ibm-plex-sans/ibm-plex-sans-latin-400-normal.woff2",
    "newsreader/newsreader-latin-400-italic.woff2",
    "ibm-plex-sans/ibm-plex-sans-latin-600-normal.woff2",
)
SPRITE = """<svg class="sprite" aria-hidden="true" focusable="false" width="0" height="0">
  <symbol id="i-check" viewBox="0 0 16 16"><path d="M3 8.5l3.2 3.2L13 4.8"/></symbol>
  <symbol id="i-arrow" viewBox="0 0 16 16"><path d="M3 8h10M9 4l4 4-4 4"/></symbol>
  <symbol id="i-lock" viewBox="0 0 16 16"><rect x="3" y="7" width="10" height="7" rx="1.5"/>{LOCK}</symbol>
  <symbol id="i-menu" viewBox="0 0 16 16"><path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h11"/></symbol>
</svg>""".replace("{LOCK}", '<path d="M5.5 7V5a2.5 2.5 0 015 0v2"/>')


def root_of(path: str) -> str:
    return "../" * path.count("/")


def links(lang: Lang, page: Page, root: str, cls: str = "", with_home: bool = False) -> str:
    out = []
    for p in lang.pages:
        if p.key == "home" and not with_home:
            continue
        href = root + p.path if p.path else root or "./"
        current = ' aria-current="page"' if p.key == page.key else ""
        out.append(f'{cls}<a href="{href}"{current}>{p.nav}</a>')
    return "\n".join(out)


def render(lang: Lang, page: Page) -> str:
    root = root_of(page.path)
    other = EN if lang is NL else NL
    twin = next(p for p in other.pages if p.key == page.key)
    twin_href = root + twin.path if twin.path else root
    home_href = root + lang.prefix if lang.prefix else root or "./"
    body = (SRC / lang.code / f"{page.src}.html").read_text(encoding="utf-8").replace("{{ROOT}}", root)
    preload = "\n".join(
        f'<link rel="preload" href="{root}fonts/{f}" as="font" type="font/woff2" crossorigin>' for f in FONTS
    )
    brand = '<span class="mark" aria-hidden="true"></span><span class="name">{{DISPLAY_NAME}}</span>'
    switch = f'lang="{other.code}" hreflang="{other.code}"'
    mail = f"mailto:{{{{CONTACT_EMAIL}}}}?subject={lang.demo_subject}"
    footer_links = "\n".join(
        [
            *(f'      <li><a href="{root + p.path}">{p.nav}</a></li>' for p in lang.pages if p.key != "home"),
            f'      <li><a href="{mail}">{{{{CONTACT_EMAIL}}}}</a></li>',
            f'      <li><a href="{twin_href}" {switch}>{lang.other_label}</a></li>',
        ]
    )
    facts = "\n".join(f"      <li>{f}</li>" for f in lang.facts)
    return f"""<!doctype html>
<html lang="{lang.code}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<meta name="referrer" content="no-referrer">
<meta name="color-scheme" content="light dark">
<title>{page.title}</title>
<meta name="description" content="{page.description}">
{preload}
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}site.css">
<link rel="alternate" hreflang="{other.code}" href="{twin_href}">
</head>
<body class="pg-{page.key}">
<a class="skip" href="#main">{lang.skip}</a>

{SPRITE}

<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="{home_href}" aria-label="{{{{DISPLAY_NAME}}}}, {lang.home}">
      {brand}
    </a>
    <nav class="nav" aria-label="{lang.main_nav}">
{links(lang, page, root, "      ")}
    </nav>
    <details class="menu">
      <summary aria-label="{lang.menu}"><svg class="ic" aria-hidden="true"><use href="#i-menu"/></svg></summary>
      <nav class="menu-panel" aria-label="{lang.menu}">
{links(lang, page, root, "        ", with_home=True)}
      </nav>
    </details>
    <a class="lang" href="{twin_href}" {switch} aria-label="{lang.other_label}">{other.code.upper()}</a>
    <a class="btn btn-s" href="{mail}">{lang.demo}</a>
  </div>
</header>

<main id="main">
{body.rstrip()}
</main>

<footer class="foot">
  <div class="wrap foot-in">
    <div class="foot-brand">
      <span class="brand">{brand}</span>
      <p>{lang.tagline}</p>
    </div>
    <ul class="foot-facts">
{facts}
    </ul>
    <ul class="foot-links">
{footer_links}
    </ul>
  </div>
</footer>
</body>
</html>
"""


def build() -> dict[Path, str]:
    return {OUT / p.path / "index.html": render(lang, p) for lang in LANGS for p in lang.pages}


def main(argv: list[str]) -> int:
    pages = build()
    if "--check" in argv:
        stale = [
            str(f.relative_to(ROOT)) for f, text in pages.items() if not f.exists() or f.read_text("utf-8") != text
        ]
        if stale:
            print("site: out of date, run `uv run python scripts/build_site.py`: " + ", ".join(stale))
            return 1
        print(f"site: ok ({len(pages)} pages)")
        return 0
    for f, text in pages.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    print(f"site: wrote {len(pages)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
