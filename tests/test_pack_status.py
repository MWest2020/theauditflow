"""The status table per standard pack: read from the repository, shown on the site and in the docs, and
never calling a pack tested beyond what was measured (issues #52, #55, #56)."""

from __future__ import annotations

import re
from pathlib import Path

from theauditflow import pack_status
from theauditflow.packs.loader import discover_pack_ids, load_pack

REPO = Path(__file__).resolve().parents[1]
SITE = REPO / "site"


def test_every_pack_on_disk_has_a_row_with_the_counts_of_its_files() -> None:
    rows = {r.pack: r for r in pack_status.rows()}
    assert set(rows) == set(discover_pack_ids(REPO / "normpacks")) - {"demo-baseline-1"}
    for r in rows.values():
        pack = load_pack(REPO / "normpacks", r.pack)
        assert r.in_pack == len(pack.requirements)
        assert r.reviewed == pack.reviewer.checked_against_licensed_copy
        assert 0 < r.measured <= r.in_pack and 0 <= r.within <= r.measured
        assert r.gaps["en"] and len(r.gaps["en"]) == len(r.gaps["nl"])
        assert not r.passed or r.within >= r.need  # never passed below the share of accepted answers


def test_the_demo_packs_are_read_from_the_demo_report_with_the_default_share() -> None:
    rows = {r.pack: r for r in pack_status.rows()}
    report = (REPO / "docs/reference/eval-2026-12-25.md").read_text(encoding="utf-8")
    m = re.search(r"ISO 9001: proposals within the accepted states[^|]*\| (\d+) of (\d+) \|", report)
    assert m and (rows["iso9001-2015"].within, rows["iso9001-2015"].measured) == (int(m[1]), int(m[2]))
    assert rows["iso9001-2015"].passed == (int(m[1]) >= -(-8 * int(m[2]) // 10))


def test_the_site_and_the_docs_show_the_generated_table() -> None:
    for lang, page in (("nl", "normen"), ("en", "en/standards")):
        html = (SITE / page / "index.html").read_text(encoding="utf-8")
        assert pack_status.html_table(lang) in html
    doc = (REPO / "docs/reference/norm-packs.md").read_text(encoding="utf-8")
    assert pack_status.markdown_table() in doc


def test_a_pack_with_a_pending_licence_check_is_not_called_tested_or_offered() -> None:
    held = [r for r in pack_status.rows() if r.on_hold]
    assert any(r.pack == "soc2-tsc-2017" for r in held)  # until the AICPA terms are verified (#56)
    for lang in ("nl", "en"):
        table = pack_status.html_table(lang)
        for r in held:
            row = re.search(rf"<tr[^>]*>\s*<th[^>]*><b>{re.escape(r.name)}</b>.*?</tr>", table, re.S)
            assert row and 'class="ps-hold-row"' in row[0]
            assert "Passed" not in row[0] and "Geslaagd" not in row[0]
    for page in ("index.html", "en/index.html", "prijs/index.html", "en/pricing/index.html"):
        assert "SOC&nbsp;2" not in (SITE / page).read_text(encoding="utf-8"), page


def test_no_page_overclaims_the_packs_or_invites_loading_a_licensed_standard() -> None:
    banned = (
        "with every requirement",
        "met elke eis",
        "all 61 criteria",
        "alle 61 criteria",
        "you hold a licence for",
        "waarvoor je een licentie hebt",
        "own licensed standard",
        "gelicentieerde norm laadt",
        "Also tested",
        "Ook getest",
    )
    for page in [*SITE.rglob("*.html"), *(REPO / "site-src").rglob("*.html")]:
        text = page.read_text(encoding="utf-8")
        for phrase in banned:
            assert phrase not in text, f"{page}: {phrase}"
    assert "CIS Controls" not in "".join(p.read_text(encoding="utf-8") for p in SITE.rglob("*.html"))
