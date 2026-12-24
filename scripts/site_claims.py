"""Claims on the product site, held against the claims table (docs/reference/site-claims.md).

    uv run python scripts/site_claims.py            # list claim sentences on the built site without an entry
    uv run python scripts/site_claims.py --stale    # also list entries that no page carries any more

Every sentence on a built page (live site and style previews, both languages, including the page
title, the description, image alt texts and diagram labels) that looks like a claim must be listed in
`docs/reference/site-claims.yaml` under the id of a row in the claims table, which names its evidence
or marks it planned. A claim is a sentence of at least four words with a number or one of the words in
CLAIM_WORDS: capabilities, numbers, durations, standards, security and privacy statements, what an
offer includes. `tests/test_site.py` fails on a claim sentence without an entry, on an entry whose id
is not in the table, and on an entry that no page carries any more.
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
TABLE = ROOT / "docs" / "reference" / "site-claims.md"
ALLOWLIST = ROOT / "docs" / "reference" / "site-claims.yaml"

CLAIM_WORDS = re.compile(
    r"\d|€|%|nooit|never|altijd|always|alleen-lezen|read-only|weiger|refus|bewaa|\bkeep|\bkept|\bstor|"
    r"verwijder|delet|gemeten|measur|getest|tested|controle|check|woord voor woord|word for word|"
    r"letterlijk|literal|exact|binnen|within|duurt|\btakes\b|\buur|hour|werkdag|working day|\bEU\b|"
    r"Anthropic|Claude|Haiku|Sonnet|model|ISO|SOC|ENSIA|BIO|DigiD|Suwinet|NEN|licen|EUPL|broncode|"
    r"source code|cookie|track|privacy|verwerkersovereenkomst|processing agreement|train|back-?up|"
    r"versleutel|encrypt|database|werkruimte|workspace|auditlog|audit log|inbegrepen|included|tegoed|"
    r"allowance|token|herscan|rescan|certific|garantie|guarantee|gebouwd|\bbuilt\b|gepland|planned|"
    r"\bplan\b|klaar|ready|gratis|\bfree\b|xlsx|samenvatting|summary|bijlage|appendi|\belke?\b|\bevery|"
    r"\bieder|\bgeen\b|\bno\b",
    re.IGNORECASE,
)
BLOCKS = {
    "p", "li", "h1", "h2", "h3", "h4", "h5", "tr", "td", "th", "dt", "dd", "summary", "figcaption",
    "blockquote", "div", "label", "caption", "title", "br", "option",
}  # fmt: skip
SKIP = {"svg", "style", "script"}
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z“\"0-9€{(])")


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._cur: list[str] = []
        self._skip = 0

    def _flush(self) -> None:
        text = re.sub(r"\s+", " ", "".join(self._cur)).strip()
        if text:
            self.parts.append(text)
        self._cur = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "meta" and a.get("name") == "description" and a.get("content"):
            self.parts.append(str(a["content"]))
        for key in ("alt", "aria-label"):
            if a.get(key) and (tag in ("img", "figure") or a.get("role") == "img"):
                self.parts.append(str(a[key]))
        if tag in SKIP:
            self._skip += 1
        if tag in BLOCKS:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIP:
            self._skip = max(0, self._skip - 1)
        if tag in BLOCKS:
            self._flush()

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self._cur.append(data)

    def close(self) -> None:
        super().close()
        self._flush()


def sentences(html: str) -> list[str]:
    p = _Text()
    p.feed(html)
    p.close()
    out: list[str] = []
    for part in p.parts:
        out += [s.strip() for s in SENTENCE_END.split(part) if s.strip()]
    return out


def is_claim(sentence: str) -> bool:
    return len(sentence.split()) >= 4 and bool(CLAIM_WORDS.search(sentence))


def site_claims(site: Path = SITE) -> dict[str, set[str]]:
    """Claim sentence -> the built pages that carry it."""
    found: dict[str, set[str]] = {}
    for page in sorted(site.glob("**/index.html")):
        rel = str(page.relative_to(site))
        for s in sentences(page.read_text(encoding="utf-8")):
            if is_claim(s):
                found.setdefault(s, set()).add(rel)
    return found


def table_ids(table: Path = TABLE) -> set[str]:
    return set(re.findall(r"^\| ([A-Z]{1,2}\d{2}) \|", table.read_text(encoding="utf-8"), re.MULTILINE))


def allowlist(path: Path = ALLOWLIST) -> dict[str, str]:
    """Sentence -> claim id."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out: dict[str, str] = {}
    for cid, items in raw.items():
        for s in items:
            out[str(s)] = str(cid)
    return out


def problems() -> tuple[list[str], list[str], list[str]]:
    """(claim sentences without an entry, entries with an unknown id, entries no page carries)."""
    found = site_claims()
    allowed = allowlist()
    ids = table_ids()
    missing = sorted(s for s in found if s not in allowed)
    unknown = sorted(f"{cid}: {s}" for s, cid in allowed.items() if cid not in ids)
    stale = sorted(s for s in allowed if s not in found)
    return missing, unknown, stale


def main(argv: list[str]) -> int:
    missing, unknown, stale = problems()
    for s in missing:
        print(f"no entry: {s}")
    for s in unknown:
        print(f"unknown id: {s}")
    if "--stale" in argv:
        for s in stale:
            print(f"stale: {s}")
    print(f"site-claims: {len(missing)} without an entry, {len(unknown)} unknown ids, {len(stale)} stale")
    return 1 if missing or unknown or stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
