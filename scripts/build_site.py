"""Build the product site's pages from their sources: one shared head, header and footer per language.

    uv run python scripts/build_site.py           # write site/**/index.html from site-src/
    uv run python scripts/build_site.py --check   # fail when a page in site/ is not what the sources give

The body of each page is a fragment in `site-src/<lang>/<name>.html`. In a fragment `{{ROOT}}` is the
relative path to the site root ("", "../" or "../../"), so every link stays relative. The API fills in
`{{DISPLAY_NAME}}` and `{{CONTACT_EMAIL}}` when it serves a page; they stay as they are here.
`{{PACK_STATUS}}` becomes the status table per standard pack, generated from the packs and the evaluation
reports (`theauditflow.pack_status`); the same table is written into docs/reference/norm-packs.md.
`{{REQUIREMENTS_FULL}}` and the `{{TOKENS_...}}` fields on the price page come from `scripts/cost_model.py`
(millions of tokens, rounded), so the page cannot drift from the model.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from theauditflow import pack_status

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
    foot_pages: str  # heading above the page links in the footer
    foot_contact: str
    foot_note: str
    close_h: str
    close_p: str
    close_prices: str
    close_consultant: str
    close_consultant_subject: str
    nxt: str
    demo: str
    demo_subject: str
    tagline: str
    docs: str  # the link to the documentation in the repository (English in both languages)
    docs_links: tuple[tuple[str, str], ...]  # (path under docs/, label) in the footer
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
    foot_pages="Pagina\u2019s",
    foot_contact="Contact",
    foot_note="Eén mail is genoeg. Geen formulier, en je komt niet op een lijst.",
    close_h="Eerst een demo.",
    close_p="Mail je situatie: welke norm, welke audit en wanneer, en ongeveer hoeveel documenten. "
    "Dan laten we het voorbeeld zien.",
    close_prices="Bekijk de prijzen",
    close_consultant="Ik ben consultant",
    close_consultant_subject="Audit-prep%20scan%20voor%20meerdere%20klanten",
    nxt="Volgende",
    demo="Plan een demo",
    demo_subject="Demo%20audit-prep%20scan",
    tagline="Klaar voor de audit, geen certificaat.",
    docs="Documentatie",
    docs_links=(
        ("index.md#using-it", "Overzicht (Engels)"),
        ("explanation/how-lantri-works.md", "Hoe het werkt (Engels)"),
        ("how-to/first-scan.md", "Je eerste scan (Engels)"),
    ),
    facts=("Hulpmiddel, geen certificering", "Geen tracking, geen cookies", "Broncode onder EUPL-1.2"),
    pages=(
        Page(
            "home",
            "",
            "home",
            "Home",
            "{{DISPLAY_NAME}}: weet vóór de audit waar je staat, voor elke norm",
            "{{DISPLAY_NAME}} leest je beleid en procedures waar ze al staan, alleen-lezen. Per eis zie je wat "
            "is vastgelegd en wat ontbreekt, met het letterlijke citaat en de vindplaats.",
        ),
        Page(
            "proof",
            "bewijs/",
            "proof",
            "Het bewijs",
            "Het bewijs: drie bevindingen en zelf beslissen · {{DISPLAY_NAME}}",
            "Drie bevindingen uit een voorbeeld, elk met het letterlijke citaat en de vindplaats, "
            "en een voorbeeld waarin je zelf besluit.",
        ),
        Page(
            "standards",
            "normen/",
            "standards",
            "Normen",
            "Normpakketten: zo werken ze en hoe ver ze getest zijn · {{DISPLAY_NAME}}",
            "Per clausule één vraag in eigen woorden, nooit de tekst van de norm. Per pakket hoeveel eisen erin "
            "zitten, hoeveel er gemeten zijn en met welke uitkomst.",
        ),
        Page(
            "package",
            "wat-je-krijgt/",
            "package",
            "Wat je krijgt",
            "Wat je krijgt: het rapport, het werkboek en de geplande samenvatting · {{DISPLAY_NAME}}",
            "Een rapport voor het managementoverleg en een werkboek (xlsx), elke bevinding met haar citaat; "
            "een samenvatting van hooguit vier pagina\u2019s is gepland.",
        ),
        Page(
            "price",
            "prijs/",
            "price",
            "Prijs",
            "Prijs: de audit-prep scan, een abonnement of open source · {{DISPLAY_NAME}}",
            "Eén prijs per aanbod: de audit-prep scan, de scan met adviesdag, een abonnement of zelf draaien. "
            "Wat je krijgt, wat er niet in zit, en de vragen die je stelt voordat je ja zegt.",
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
    foot_pages="Pages",
    foot_contact="Contact",
    foot_note="One email is enough. No form, and you will not be added to a mailing list.",
    close_h="A demo first.",
    close_p="Email us your situation: which standard, which audit and when, and roughly how many documents. "
    "We will show you the example.",
    close_prices="See the prices",
    close_consultant="I am a consultant",
    close_consultant_subject="Audit-prep%20scan%20for%20several%20clients",
    nxt="Next",
    demo="Book a demo",
    demo_subject="Demo%20audit-prep%20scan",
    tagline="Audit-ready, not a certificate.",
    docs="Documentation",
    docs_links=(
        ("index.md#using-it", "Overview"),
        ("explanation/how-lantri-works.md", "How it works"),
        ("how-to/first-scan.md", "Your first scan"),
    ),
    facts=("A finding aid, not certification", "No tracking, no cookies", "Source code under EUPL-1.2"),
    pages=(
        Page(
            "home",
            "en/",
            "home",
            "Home",
            "{{DISPLAY_NAME}}: know where you stand before the audit, for any standard",
            "{{DISPLAY_NAME}} reads your policies and procedures where they already live, read-only. For each "
            "requirement you see what is documented and what is missing, with the exact quote and where it was found.",
        ),
        Page(
            "proof",
            "en/proof/",
            "proof",
            "The proof",
            "The proof: three findings and deciding yourself · {{DISPLAY_NAME}}",
            "Three findings from an example, each with the exact quote and where it was found, "
            "and an example in which you decide.",
        ),
        Page(
            "standards",
            "en/standards/",
            "standards",
            "Standards",
            "Standard packs: how they work and how far they are tested · {{DISPLAY_NAME}}",
            "One question per clause in our own words, never the text of the standard. Per pack how many "
            "requirements it holds, how many were measured and with what result.",
        ),
        Page(
            "package",
            "en/what-you-get/",
            "package",
            "What you get",
            "What you get: the report, the workbook and the planned summary · {{DISPLAY_NAME}}",
            "A report for the management meeting and a workbook (xlsx), every finding with its quote; "
            "a summary of at most four pages is planned.",
        ),
        Page(
            "price",
            "en/pricing/",
            "price",
            "Pricing",
            "Pricing: the audit-prep scan, a subscription or open source · {{DISPLAY_NAME}}",
            "One price per offer: the audit-prep scan, the scan with an advice day, a subscription or running it "
            "yourself. What you get, what is not included, and the questions to ask before you say yes.",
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
    "geist/geist-latin-wght-normal.woff2",
    "newsreader/newsreader-latin-wght-normal.woff2",
    "newsreader/newsreader-latin-wght-italic.woff2",
    "geist-mono/geist-mono-latin-wght-normal.woff2",
)


@dataclass(frozen=True)
class Style:
    """A style preview: the same pages and markup under site/preview/<key>/, with their own stylesheet
    (site/styles/<key>.css, which loads its own fonts with @font-face). The live site keeps site.css
    until the owner picks one. A preview is built only when its stylesheet exists."""

    key: str
    name: str


STYLES = (Style("a", "A"), Style("b", "B"), Style("c", "C"))


def styles() -> tuple[Style, ...]:
    return STYLES


PREVIEW_BAR = {
    "nl": ("Stijlvoorbeeld", "Huidige stijl", "Stijlvoorbeelden"),
    "en": ("Style preview", "Current style", "Style previews"),
}

# One icon set: 24 px grid, stroke only (width and caps are set in site.css on .ic), drawn for this site.
ICONS = {
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "arrow": '<path d="M4 12h16M14 6l6 6-6 6"/>',
    "chevron": '<path d="M6 9l6 6 6-6"/>',
    "x": '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    "minus": '<path d="M6 12h12"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "neq": '<path d="M5 9h14M5 15h14M16 4.5L8 19.5"/>',
    "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8.5 11V8a3.5 3.5 0 017 0v3"/>',
    "file": '<path d="M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h4"/>',
    "folder": '<path d="M3 8a2 2 0 012-2h4l2 2h8a2 2 0 012 2v7a2 2 0 01-2 2H5a2 2 0 01-2-2z"/>',
    "shield": '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2.2 2.2L15 10.4"/>',
    "quote": '<path d="M5 5h14v11h-8l-4 4v-4H5z"/><path d="M9 9.5h6M9 12.5h4"/>',
    "users": '<circle cx="9" cy="8.5" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/>'
    '<circle cx="17" cy="9.5" r="2.3"/><path d="M17 14.3c2.3.3 4 2.6 4 5.7"/>',
    "chart": '<path d="M4 4v16h16M8.5 16v-4M12.5 16V8M16.5 16v-6"/>',
    "list": '<path d="M10 7h10M10 12h10M10 17h10M4 7l1.2 1.2L7.4 6M4 12l1.2 1.2L7.4 11M4 17l1.2 1.2L7.4 16"/>',
    "eye": '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',  # noqa: E501
    "code": '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 5l-3 14"/>',
    "tag": '<path d="M3 12.5V4h8.5L21 13.5 13.5 21z"/><circle cx="7.8" cy="8.8" r="1.3"/>',
    "server": '<rect x="4" y="4" width="16" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="16" height="6.5" rx="1.5"/>'  # noqa: E501
    '<path d="M7.5 7.25h.01M7.5 16.75h.01"/>',
    "db": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>',  # noqa: E501
    "key": '<circle cx="8" cy="15.5" r="4"/><path d="M11 12.5L20 3.5M16 7.5l3 3"/>',
    "model": '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.8 5.8l2.7 2.7M15.5 15.5l2.7 2.7M18.2 5.8l-2.7 2.7M8.5 15.5l-2.7 2.7"/>',  # noqa: E501
    "search": '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.6-4.6M8.6 11l1.8 1.8 3-3.2"/>',
    "decide": '<circle cx="10" cy="8" r="3.5"/><path d="M3 20c0-3.9 3.1-7 7-7 1 0 2 .2 2.9.6M14.5 17.5l2.2 2.2 4.3-4.6"/>',  # noqa: E501
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 7.5L12 13l8.5-5.5"/>',
}
SPRITE = (
    '<svg class="sprite" aria-hidden="true" focusable="false" width="0" height="0">\n'
    + "\n".join(f'  <symbol id="i-{k}" viewBox="0 0 24 24">{v}</symbol>' for k, v in ICONS.items())
    + "\n</svg>"
)


def icon(name: str, cls: str = "ic") -> str:
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'


# ---------------------------------------------------------------------------------------------------
# Diagrams: inline SVG, one definition for both languages. A fragment asks for one with {{DIAGRAM:name}}.
# Each is drawn twice, as a row (wide screens) and as a column (narrow screens); site.css shows one.
# A node is (icon, title, [lines], tag); an edge is (label, [lines of the refused way back]).

DIAGRAMS: dict[str, dict[str, dict[str, Any]]] = {
    "trace": {
        "nl": {
            "label": "Van samenvatting naar bewijs: een bevinding op pagina 1 van de samenvatting verwijst naar de "
            "bijlage met de eis, het letterlijke citaat en de vindplaats, en die vindplaats wijst naar je eigen document.",  # noqa: E501
            "nodes": [
                ("file", "Samenvatting, pagina 1", ["de bevinding in één regel,", "met een pijl naar de bijlage"], ""),
                ("quote", "Bijlage B of C", ["de eis, het letterlijke citaat", "en de vindplaats"], ""),
                ("folder", "Je eigen document", ["in Nextcloud of Google Drive,", "op de genoemde kop of pagina"], ""),
            ],
            "edges": [("pijl naar B-02", []), ("vindplaats", [])],
        },
        "en": {
            "label": "From summary to evidence: a finding on page 1 of the summary points to the appendix with the "
            "requirement, the exact quote and where it was found, and that location points to your own document.",
            "nodes": [
                ("file", "Summary, page 1", ["the finding in one line,", "with an arrow to the appendix"], ""),
                ("quote", "Appendix B or C", ["the requirement, the exact", "quote and where it was found"], ""),
                ("folder", "Your own document", ["in Nextcloud or Google Drive,", "at the heading or page named"], ""),
            ],
            "edges": [("arrow to B-02", []), ("location", [])],
        },
    },
    "data": {
        "nl": {
            "label": "Waar de tekst heen gaat: de bestanden blijven in je Nextcloud of Google Drive en worden alleen-lezen "  # noqa: E501
            "gelezen; schrijven wordt door code geweigerd. {{DISPLAY_NAME}} bewaart de uitgelezen tekst, de citaten, de "  # noqa: E501
            "besluiten en het auditlog, nooit de bestanden. Het taalmodel krijgt tekst in stukken met de vraag per eis, "  # noqa: E501
            "geen bestanden en geen inloggegevens. Een EU-regio voor het model is een plan.",
            "nodes": [
                ("folder", "Je Nextcloud of Drive", ["de bestanden blijven hier,", "ongewijzigd"], ""),
                (
                    "db",
                    "{{DISPLAY_NAME}}",
                    ["bewaart tekst, citaten, besluiten", "en auditlog; nooit de bestanden"],
                    "",
                ),
                (
                    "model",
                    "Taalmodel",
                    ["krijgt tekst en de vraag per eis;", "geen bestanden of logins"],
                    "EU-regio: plan",
                ),
            ],
            "edges": [("alleen-lezen", ["schrijven: door", "code geweigerd"]), ("tekst in stukken", [])],
        },
        "en": {
            "label": "Where the text goes: the files stay in your Nextcloud or Google Drive and are read read-only; "
            "writing is refused by code. {{DISPLAY_NAME}} keeps the extracted text, the quotes, the decisions and the "
            "audit log, never the files. The language model gets text in chunks with the question per requirement, "
            "no files and no logins. An EU region for the model is a plan.",
            "nodes": [
                ("folder", "Your Nextcloud or Drive", ["the files stay here,", "unchanged"], ""),
                ("db", "{{DISPLAY_NAME}}", ["keeps text, quotes, decisions and", "the audit log; never the files"], ""),
                (
                    "model",
                    "Language model",
                    ["gets text and the question per", "requirement; no files or logins"],
                    "EU region: plan",
                ),
            ],
            "edges": [("read-only", ["writing:", "refused by code"]), ("text in chunks", [])],
        },
    },
}


def _tag(x: float, y: float, text: str, anchor_end: bool = True) -> str:
    w = 22 + 6.6 * len(text)
    x0 = x - w if anchor_end else x
    return (
        f'<rect class="dg-tagbox" x="{x0:.1f}" y="{y:.1f}" width="{w:.1f}" height="24" rx="12"/>'
        f'<text class="dg-tag" x="{x0 + w / 2:.1f}" y="{y + 16:.1f}" text-anchor="middle">{text}</text>'
    )


def _diagram_row(d: dict[str, Any]) -> str:
    nodes, edges = d["nodes"], d["edges"]
    n = len(nodes)
    width, h, top, gap = 1120, 160, 8, 158
    w = (width - gap * (n - 1)) / n
    out = [f'<svg class="dg dg-row" viewBox="0 0 {width} {top * 2 + h}" role="img" aria-label="{d["label"]}">']
    for i, (ic, title, lines, tag) in enumerate(nodes):
        x = i * (w + gap)
        out.append(
            f'<rect class="dg-node" x="{x + 0.5:.1f}" y="{top + 0.5}" width="{w - 1:.1f}" height="{h - 1}" rx="16"/>'
        )
        out.append(f'<rect class="dg-tile" x="{x + 20:.1f}" y="{top + 20}" width="44" height="44" rx="11"/>')
        out.append(f'<use class="dg-ic" href="#i-{ic}" x="{x + 31:.1f}" y="{top + 31}" width="22" height="22"/>')
        out.append(f'<text class="dg-t" x="{x + 20:.1f}" y="{top + 96}">{title}</text>')
        for j, line in enumerate(lines):
            out.append(f'<text class="dg-l" x="{x + 20:.1f}" y="{top + 120 + j * 20}">{line}</text>')
        if tag:
            out.append(_tag(x + w - 18, top + 30, tag))
    for i, (label, back) in enumerate(edges):
        x0, x1 = i * (w + gap) + w + 16, (i + 1) * (w + gap) - 16
        mid, cy = (x0 + x1) / 2, top + h / 2 - (20 if back else 0)
        out.append(f'<path class="dg-edge" d="M{x0:.1f} {cy}H{x1 - 1:.1f}"/>')
        out.append(f'<path class="dg-edge" d="M{x1 - 7:.1f} {cy - 6}l6.5 6-6.5 6"/>')
        out.append(f'<text class="dg-e" x="{mid:.1f}" y="{cy - 14}" text-anchor="middle">{label}</text>')
        if back:
            by = cy + 34
            out.append(f'<path class="dg-dash dg-no" d="M{x1:.1f} {by}H{mid + 15:.1f}"/>')
            out.append(f'<circle class="dg-nobox" cx="{mid:.1f}" cy="{by}" r="11"/>')
            out.append(f'<path class="dg-nox" d="M{mid - 4:.1f} {by - 4}l8 8m0-8l-8 8"/>')
            for j, line in enumerate(back):
                out.append(
                    f'<text class="dg-no-t" x="{mid:.1f}" y="{by + 30 + j * 17}" text-anchor="middle">{line}</text>'
                )
    out.append("</svg>")
    return "".join(out)


def _diagram_col(d: dict[str, Any]) -> str:
    nodes, edges = d["nodes"], d["edges"]
    width, gap = 360, 64
    y = 4.0
    body: list[str] = []
    for i, (ic, title, lines, tag) in enumerate(nodes):
        h = 104 + (32 if tag else 0)
        body.append(f'<rect class="dg-node" x="0.5" y="{y + 0.5}" width="{width - 1}" height="{h - 1}" rx="16"/>')
        body.append(f'<rect class="dg-tile" x="16" y="{y + 16}" width="44" height="44" rx="11"/>')
        body.append(f'<use class="dg-ic" href="#i-{ic}" x="27" y="{y + 27}" width="22" height="22"/>')
        body.append(f'<text class="dg-t" x="76" y="{y + 36}">{title}</text>')
        for j, line in enumerate(lines):
            body.append(f'<text class="dg-l" x="76" y="{y + 60 + j * 20}">{line}</text>')
        if tag:
            body.append(_tag(76, y + 96, tag, anchor_end=False))
        y += h
        if i < len(edges):
            label, back = edges[i]
            body.append(f'<path class="dg-edge" d="M38 {y + 9}V{y + gap - 10}"/>')
            body.append(f'<path class="dg-edge" d="M32 {y + gap - 17}l6 6.5 6-6.5"/>')
            if back:
                body.append(f'<text class="dg-e" x="62" y="{y + gap / 2 - 5}">{label}</text>')
                body.append(f'<text class="dg-no-t" x="62" y="{y + gap / 2 + 14}">{" ".join(back)}</text>')
            else:
                body.append(f'<text class="dg-e" x="62" y="{y + gap / 2 + 5}">{label}</text>')
            y += gap
    return (
        f'<svg class="dg dg-col" viewBox="0 0 {width} {y + 4:.0f}" role="img" aria-label="{d["label"]}">'
        + "".join(body)
        + "</svg>"
    )


def diagram(name: str, lang: str) -> str:
    d = DIAGRAMS[name][lang]
    return f'<div class="diagram diagram-{name}">{_diagram_row(d)}{_diagram_col(d)}</div>'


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


def preview_bar(lang: Lang, page: Page, style: Style, root: str) -> str:
    """A thin bar on preview pages: which style this is, and the same page in the others."""
    label, current, group = PREVIEW_BAR[lang.code]
    to_site = root + "../../"  # the preview root is site/preview/<key>/
    items = [f'<a href="{to_site + page.path if page.path else to_site}">{current}</a>']
    for st in styles():
        href = f"{to_site}preview/{st.key}/{page.path}"
        here = ' aria-current="page"' if st.key == style.key else ""
        items.append(f'<a href="{href}"{here}>{st.name}</a>')
    return f'<nav class="pv-bar" aria-label="{group}"><span class="pv-label">{label}</span>' + "".join(items) + "</nav>"


@cache
def cost_fields() -> dict[str, str]:
    """The price page's numbers, from the cost model: both full packs, default profile."""
    spec = importlib.util.spec_from_file_location("cost_model", ROOT / "scripts" / "cost_model.py")
    assert spec and spec.loader
    cm = importlib.util.module_from_spec(spec)
    sys.modules["cost_model"] = cm  # dataclasses look their module up
    spec.loader.exec_module(cm)
    full = sum(cm.STANDARDS.values())

    def millions(tokens: dict[str, Any]) -> str:
        t = cm.total(tokens)
        return str(round((t.tin + t.tout) / 1e6))

    return {
        "REQUIREMENTS_FULL": str(full),
        "TOKENS_FULL_250": millions(cm.scan(250, full)),
        "TOKENS_RESCAN_250": millions(cm.rescan(250, full)),
        "TOKENS_FULL_1000": millions(cm.scan(1_000, full)),
    }


def render(lang: Lang, page: Page, style: Style | None = None) -> str:
    root = root_of(page.path)  # to the root of the pages: the site, or the preview's own tree
    assets = root + ("../../" if style else "")  # to the site root, where fonts, images and stylesheets live
    other = EN if lang is NL else NL
    twin = next(p for p in other.pages if p.key == page.key)
    twin_href = root + twin.path if twin.path else root
    home_href = root + lang.prefix if lang.prefix else root or "./"
    body = (SRC / lang.code / f"{page.src}.html").read_text(encoding="utf-8")
    body = body.replace("{{ROOT}}img/", assets + "img/").replace("{{ROOT}}fonts/", assets + "fonts/")
    body = body.replace("{{ROOT}}", root)
    for name in DIAGRAMS:
        body = body.replace(f"{{{{DIAGRAM:{name}}}}}", diagram(name, lang.code))
    for name, value in cost_fields().items():
        body = body.replace(f"{{{{{name}}}}}", value)
    if "{{PACK_STATUS}}" in body:
        body = body.replace("{{PACK_STATUS}}", pack_status.html_table(lang.code))
    preload = "\n".join(  # previews load their fonts from their own stylesheet
        f'<link rel="preload" href="{assets}fonts/{f}" as="font" type="font/woff2" crossorigin>'
        for f in (() if style else FONTS)
    )
    sheets = f'<link rel="stylesheet" href="{assets}site.css">'
    bar = ""
    if style:
        sheets = (
            f'<link rel="stylesheet" href="{assets}styles/{style.key}.css">\n'
            f'<link rel="stylesheet" href="{assets}styles/preview-bar.css">'
        )
        bar = preview_bar(lang, page, style, root) + "\n"
    brand = (
        '<svg class="mark" aria-hidden="true" viewBox="0 0 28 28"><rect class="mark-bg" width="28" height="28" rx="8"/>'
        '<path class="mark-fg" d="M8 14.5l4.2 4.2L20.5 10"/></svg><span class="name">{{DISPLAY_NAME}}</span>'
    )
    switch = f'lang="{other.code}" hreflang="{other.code}"'
    mail = f"mailto:{{{{CONTACT_EMAIL}}}}?subject={lang.demo_subject}"
    price = next(p for p in lang.pages if p.key == "price")
    if page.key == "price":  # the contact box of the price page: old links to #contact land here
        close_id = ' id="contact"'
        consult = f"mailto:{{{{CONTACT_EMAIL}}}}?subject={lang.close_consultant_subject}"
        second = f'<a class="btn btn-ghost btn-l" href="{consult}">'
        second += f"{lang.close_consultant}</a>"
    else:
        close_id = ""
        second = f'<a class="btn btn-ghost btn-l" href="{root + price.path}">{lang.close_prices}</a>'
    lang_code = other.code.upper()
    lang_label = f"{lang_code}: {lang.other_label}"
    page_links = "\n".join(
        f'        <li><a href="{root + p.path if p.path else root or "./"}">{p.nav}</a></li>' for p in lang.pages
    )
    facts = "\n".join(f"      <li>{icon('check')}{f}</li>" for f in lang.facts)
    docs_href = "{{DOCS_URL}}/" + lang.docs_links[0][0]
    docs_links = "\n".join(
        f'        <li><a href="{{{{DOCS_URL}}}}/{path}">{label}</a></li>' for path, label in lang.docs_links
    )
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
<link rel="icon" href="{assets}favicon.svg" type="image/svg+xml">
{sheets}
<link rel="alternate" hreflang="{other.code}" href="{twin_href}">
</head>
<body class="pg-{page.key}">
<a class="skip" href="#main">{lang.skip}</a>
{bar}
{SPRITE}

<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="{home_href}" aria-label="{{{{DISPLAY_NAME}}}}, {lang.home}">
      {brand}
    </a>
    <nav class="nav" aria-label="{lang.main_nav}">
{links(lang, page, root, "      ")}
      <a href="{docs_href}">{lang.docs}</a>
    </nav>
    <div class="top-act">
      <a class="lang" href="{twin_href}" {switch} aria-label="{lang_label}">{lang_code}</a>
      <a class="btn btn-s" href="{mail}">{lang.demo}</a>
      <details class="menu">
        <summary aria-label="{lang.menu}">{icon("menu")}</summary>
        <nav class="menu-panel" aria-label="{lang.menu}">
{links(lang, page, root, "          ", with_home=True)}
          <a href="{docs_href}">{lang.docs}</a>
          <a class="menu-lang" href="{twin_href}" {switch}>{lang.other_label}</a>
        </nav>
      </details>
    </div>
  </div>
</header>

<main id="main">
{body.rstrip()}

<section class="close" aria-labelledby="h-close">
  <div class="wrap">
    <div class="close-in"{close_id}>
      <div class="close-main">
        <h2 id="h-close">{lang.close_h}</h2>
        <p>{lang.close_p}</p>
        <p class="close-small">{lang.foot_note} <a class="mail" href="{mail}">{{{{CONTACT_EMAIL}}}}</a></p>
      </div>
      <div class="close-act">
        <a class="btn btn-l" href="{mail}">{lang.demo} {icon("arrow")}</a>
        {second}
      </div>
    </div>
  </div>
</section>
</main>

<footer class="foot">
  <div class="wrap foot-in">
    <div class="foot-brand">
      <span class="brand">{brand}</span>
      <p>{lang.tagline}</p>
      <ul class="foot-facts">
{facts}
      </ul>
    </div>
    <div class="foot-col">
      <p class="foot-h">{lang.foot_pages}</p>
      <ul class="foot-links">
{page_links}
      </ul>
      <p class="foot-h">{lang.docs}</p>
      <ul class="foot-links">
{docs_links}
      </ul>
    </div>
    <div class="foot-col">
      <p class="foot-h">{lang.foot_contact}</p>
      <ul class="foot-links">
        <li><a href="{mail}">{{{{CONTACT_EMAIL}}}}</a></li>
        <li><a href="{twin_href}" {switch}>{lang.other_label}</a></li>
      </ul>
    </div>
  </div>
</footer>
</body>
</html>
"""


NORM_PACKS = ROOT / "docs" / "reference" / "norm-packs.md"


def build() -> dict[Path, str]:
    pages = {OUT / p.path / "index.html": render(lang, p) for lang in LANGS for p in lang.pages}
    pages[NORM_PACKS] = pack_status.with_table(NORM_PACKS.read_text(encoding="utf-8"))
    for st in styles():
        if (OUT / "styles" / f"{st.key}.css").exists():
            for lang in LANGS:
                for p in lang.pages:
                    pages[OUT / "preview" / st.key / p.path / "index.html"] = render(lang, p, st)
    return pages


def main(argv: list[str]) -> int:
    pages = build()
    if "--check" in argv:
        stale = [
            str(f.relative_to(ROOT)) for f, text in pages.items() if not f.exists() or f.read_text("utf-8") != text
        ]
        if stale:
            print("site or norm-packs.md out of date, run `uv run python scripts/build_site.py`: " + ", ".join(stale))
            return 1
        print(f"site: ok ({len(pages)} files)")
        return 0
    for f, text in pages.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    print(f"site: wrote {len(pages)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
