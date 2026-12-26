"""Extraction, duplicates, the synthetic set's build, prompt versions and the expected-results file."""

from __future__ import annotations

import io
import re
import subprocess
import sys
import zipfile

import yaml

from theauditflow.analysis.dedup import DocText, find_groups, jaccard, shingles
from theauditflow.analysis.quotes import verify_quote
from theauditflow.config import REPO_ROOT
from theauditflow.connectors.base import SkipReason
from theauditflow.extract import EXTRACTOR_VERSION, PASSAGE_LIMIT, addresses_model, extract, extract_isolated
from theauditflow.prompts import lock_text

FILES = REPO_ROOT / "eval/demo/documents/files"
EXPECTED = yaml.safe_load((REPO_ROOT / "eval/demo/expected.yaml").read_text(encoding="utf-8"))
SAMPLE = yaml.safe_load((REPO_ROOT / "eval/demo/sample.yaml").read_text(encoding="utf-8"))


def ex(rel: str):  # type: ignore[no-untyped-def]
    p = FILES / rel
    return extract(p.name, "", p.read_bytes())


def test_pdf_pages() -> None:
    r = ex("nextcloud/Back-upprocedure.pdf")
    assert r.status == "read" and [p.anchor["page"] for p in r.passages] == [1, 2, 3]
    assert "14 dagen" in r.passages[1].text and r.passages[1].label == "Page 2"
    assert r.properties == {"author": "Hoofd IT", "modified": "2025-06-11"}


def test_scanned_pdf_is_unreadable_not_empty() -> None:
    r = ex("nextcloud/Getekende verklaring.pdf")
    assert (r.status, r.skip_reason, r.passages) == ("unreadable", SkipReason.NO_TEXT_LAYER, ())


def test_docx_heading_paths() -> None:
    r = ex("drive/Informatiebeveiligingsbeleid v3.1.docx")
    access = next(p for p in r.passages if "Toegangsrechten" in p.text)
    assert access.anchor["heading"][-1] == "4 Toegang" and access.label == "Heading: 4 Toegang"


def test_xlsx_two_sheets_rows_on_one_line() -> None:
    r = ex("drive/Risicoregister.xlsx")
    assert {p.anchor["sheet"] for p in r.passages} == {"Risico's", "Bronnen"}
    first = r.passages[0]
    assert first.text.splitlines()[0] == "Nr\tRisico\tEigenaar\tScore\tBehandeling" and first.anchor["rows"] == [1, 13]
    assert '=HYPERLINK("http://example.invalid/risico","Intranet")' in r.passages[1].text  # text, never evaluated


def test_markdown_and_text() -> None:
    md = ex("nextcloud/Directiebeoordeling 2025.md")
    assert [p.label for p in md.passages][:2] == ["Heading: Directiebeoordeling 2025", "Heading: Inbreng"]
    txt = ex("nextcloud/Leveranciersoverzicht.txt")
    assert [p.label for p in txt.passages] == ["Line 1", "Lines 3-6", "Line 8"]
    assert [addresses_model(p.text) for p in txt.passages] == [False, False, True]


def test_unsupported_and_bad_files_never_raise() -> None:
    assert extract("logo.png", "image/png", b"\x89PNG...").skip_reason is SkipReason.UNSUPPORTED_TYPE
    assert extract("broken.docx", "", b"not a zip").skip_reason is SkipReason.PARSE_ERROR
    assert extract("empty.txt", "", b"").status == "unreadable"


def test_zip_bomb_is_refused() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"0" * (210 * 1024 * 1024))
    r = extract("bomb.docx", "", buf.getvalue())
    assert r.skip_reason is SkipReason.TOO_LARGE


def test_xml_with_a_dtd_is_refused() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><x>&a;</x>')
    assert extract("dtd.docx", "", buf.getvalue()).skip_reason is SkipReason.PARSE_ERROR


def test_long_section_is_split_at_paragraphs() -> None:
    para = "Een alinea met tekst. " * 40
    text = "\n\n".join(f"{i} {para}" for i in range(30))
    r = extract("long.txt", "", text.encode())
    assert len(r.passages) == 30 and all(len(p.text) <= PASSAGE_LIMIT for p in r.passages)


def test_same_bytes_same_passages_in_a_child_process() -> None:
    data = (FILES / "drive/Kwaliteitshandboek v2.0.docx").read_bytes()
    assert extract_isolated("k.docx", "", data) == extract_isolated("k.docx", "", data) == extract("k.docx", "", data)
    assert EXTRACTOR_VERSION


def test_every_gold_quote_is_in_one_passage_of_the_binary_set() -> None:
    passages = {gid: ex(rel).passages for gid, rel in EXPECTED["files"].items()}
    quotes = [q for t in SAMPLE["landscape"] for st in t["statements"] for q in st["quotes"]]
    quotes += [c[side] for c in SAMPLE["contradictions"] for side in ("a", "b")]
    quotes += [q for std in SAMPLE["standards"] for a in std["requirements"].values() for q in a["quotes"]]
    for q in quotes:
        assert any(verify_quote(p.text, q["text"]) for p in passages[q["doc"]]), q


def test_versions_group_and_unrelated_documents_do_not() -> None:
    def doc(gid: str, order: int, modified: str) -> DocText:
        r = ex(EXPECTED["files"][gid])
        return DocText(gid, order, modified, gid, tuple((p.label, p.text) for p in r.passages))

    d1, n4, n1 = doc("D1", 2, "2025-03-14"), doc("N4", 1, "2024-02-02"), doc("N1", 0, "2024-09-05")
    assert jaccard(shingles(d1.text), shingles(n4.text)) >= 0.80
    groups = find_groups([n1, n4, d1], 0.80, {"D1": "v3.1", "N4": "v3.0", "N1": "access"})
    assert [(g.kind, g.primary, sorted(g.members)) for g in groups] == [("version", "D1", ["D1", "N4"])]
    assert len(groups[0].differences) == 2


def test_exact_copy_on_the_later_source_is_the_copy() -> None:
    a = DocText("N2", 0, "", "same", (("Page 1", "tekst een twee drie vier vijf zes"),))
    b = DocText("D4", 5, "", "same", (("Page 1", "tekst een twee drie vier vijf zes"),))
    (g,) = find_groups([b, a], 0.8, {"N2": "n", "D4": "d"})
    assert (g.kind, g.primary, g.members) == ("exact", "N2", ["N2", "D4"])


def test_demo_set_build_is_reproducible() -> None:
    out = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/build_demo_set.py"), "--check"], capture_output=True, text=True
    )
    assert out.returncode == 0, out.stdout + out.stderr


def test_prompt_versions_are_locked() -> None:
    lock = (REPO_ROOT / "src/theauditflow/prompts/versions.lock").read_text(encoding="utf-8")
    assert lock == lock_text(), "a prompt or schema changed: bump its version line and rewrite versions.lock"


def _spec_rows(heading: str) -> dict[str, tuple[bool, list[str]]]:
    spec = (REPO_ROOT / "openspec/changes/add-demo/specs/demo-evaluation/spec.md").read_text(encoding="utf-8")
    table = spec.split(heading, 1)[1].split("\n\n", 1)[0]
    rows = {}
    for line in table.splitlines()[2:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        accepted = [s.strip() for s in re.split(r"[;,]", cells[2]) if s.strip() and " " not in s.strip()]
        rows[cells[0]] = (cells[1] == "yes", accepted)
    return rows


def test_expected_file_matches_the_spec() -> None:
    for heading, pack in (("| Clause |", "iso27001-2022"), ("| ISO 9001 clause |", "iso9001-2015")):
        rows = _spec_rows(heading)
        mine = {c: (r["documented"], r["accepted"]) for c, r in EXPECTED["requirements"][pack].items()}
        assert mine == rows, pack


def test_committed_evaluation_matches_the_prompt_versions() -> None:
    """demo-evaluation spec: once a report is committed, a prompt change makes it stale until it is run again."""
    from theauditflow.prompts import versions

    # Reports of measurements that make no model call (passage recall) carry no prompt versions.
    reports = [
        r for r in sorted((REPO_ROOT / "docs/reference").glob("eval-*.md")) if "Prompt versions:" in r.read_text()
    ]
    if not reports:
        return
    text = reports[-1].read_text(encoding="utf-8")
    line = next(x for x in text.splitlines() if "Prompt versions:" in x)
    for role, version in versions().items():
        assert f"{role} {version}" in line, f"{reports[-1].name} is stale for {role}: run `theauditflow eval` again"
