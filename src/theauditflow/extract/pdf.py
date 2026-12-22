"""PDF: one passage per page (split at blank lines when over the limit), page-number anchors."""

from __future__ import annotations

import io

from pypdf import PdfReader

from theauditflow.connectors.base import SkipReason
from theauditflow.extract import Extraction, Passage, parse_date, split_blocks


def extract_pdf(data: bytes) -> Extraction:
    reader = PdfReader(io.BytesIO(data), strict=False)
    if reader.is_encrypted:
        return Extraction("skipped", skip_reason=SkipReason.ENCRYPTED, detail="encrypted PDF")
    props: dict[str, str] = {}
    info = reader.metadata
    if info is not None:
        if info.author:
            props["author"] = str(info.author)
        modified = parse_date(str(info.get("/ModDate") or info.get("/CreationDate") or ""))
        if modified:
            props["modified"] = modified
    passages: list[Passage] = []
    empty_pages: list[int] = []
    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            empty_pages.append(number)
            continue
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()] or [text]
        for run in split_blocks(paragraphs):
            passages.append(
                Passage(len(passages), {"page": number}, f"Page {number}", "\n\n".join(paragraphs[i] for i in run))
            )
    if not passages:
        return Extraction("unreadable", skip_reason=SkipReason.NO_TEXT_LAYER, detail="no text layer", properties=props)
    detail = f"pages without text: {', '.join(map(str, empty_pages))}" if empty_pages else ""
    return Extraction("read", tuple(passages), detail=detail, properties=props)
