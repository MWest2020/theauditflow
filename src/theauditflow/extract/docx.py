"""DOCX (and Google Docs exported to DOCX): paragraphs under one heading, tables row by row."""

from __future__ import annotations

import re

from theauditflow.extract import Extraction, Passage, split_blocks
from theauditflow.extract.ooxml import core_properties, open_zip, read_xml

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
# Heading style ids: English ("Heading2"), Dutch Word ("Kop2"), Google export ("Heading2"), and Title.
HEADING_STYLE = re.compile(r"^(?:heading|kop|berschrift|titre)\s*(\d)$", re.IGNORECASE)


def _text(el: object) -> str:
    parts = []
    for node in el.iter():  # type: ignore[attr-defined]
        if node.tag == f"{W}t":
            parts.append(node.text or "")
        elif node.tag == f"{W}tab":
            parts.append("\t")
        elif node.tag in (f"{W}br", f"{W}cr"):
            parts.append("\n")
    return "".join(parts)


def _heading_level(p: object, outline: dict[str, int]) -> int | None:
    ppr = p.find(f"{W}pPr")  # type: ignore[attr-defined]
    if ppr is None:
        return None
    lvl = ppr.find(f"{W}outlineLvl")
    if lvl is not None:
        return int(lvl.get(f"{W}val", "0")) + 1
    style = ppr.find(f"{W}pStyle")
    if style is None:
        return None
    sid = style.get(f"{W}val", "")
    if sid.lower() == "title":
        return 1
    m = HEADING_STYLE.match(sid)
    if m:
        return int(m[1])
    return outline.get(sid)


def extract_docx(data: bytes) -> Extraction:
    z = open_zip(data)
    outline: dict[str, int] = {}
    if "word/styles.xml" in z.namelist():
        for st in read_xml(z, "word/styles.xml").iter(f"{W}style"):
            lvl = st.find(f"{W}pPr/{W}outlineLvl")
            if lvl is not None:
                outline[st.get(f"{W}styleId", "")] = int(lvl.get(f"{W}val", "0")) + 1
    body = read_xml(z, "word/document.xml").find(f"{W}body")
    sections: list[tuple[list[str], list[tuple[int, str]]]] = [([], [])]
    path: list[str] = []
    index = 0
    for child in list(body) if body is not None else []:
        if child.tag == f"{W}p":
            text = _text(child).strip()
            level = _heading_level(child, outline)
            if level is not None and text:
                path = [*path[: level - 1], text]
                sections.append((list(path), []))
            elif text:
                index += 1
                sections[-1][1].append((index, text))
        elif child.tag == f"{W}tbl":
            for row in child.iter(f"{W}tr"):
                cells = [_text(tc).strip().replace("\n", " ") for tc in row.iter(f"{W}tc")]
                if any(cells):
                    index += 1
                    sections[-1][1].append((index, "\t".join(cells)))
    passages: list[Passage] = []
    for heading, paras in sections:
        if not paras:
            continue
        for run in split_blocks([t for _, t in paras]):
            first = paras[run[0]][0]
            anchor: dict[str, object] = {"heading": heading, "paragraph": first} if heading else {"paragraph": first}
            label = f"Heading: {heading[-1]}" if heading else f"Paragraph {first}"
            passages.append(Passage(len(passages), anchor, label, "\n\n".join(paras[i][1] for i in run)))
    return Extraction("read", tuple(passages), properties=core_properties(z))
