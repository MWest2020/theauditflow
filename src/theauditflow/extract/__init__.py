"""Extraction (design: extraction and anchors): bytes in, passages with anchors out. Pure functions.

`extract(name, media_type, data)` never raises for a bad file: it returns a status and a skip reason.
`extract_isolated` runs it in a child process with a time limit (ADR 0002: CPU-bound extraction in
child processes), so a hostile file cannot hang the worker. Nothing here writes to disk.
"""

from __future__ import annotations

import multiprocessing
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any, Literal

from theauditflow.connectors.base import SkipReason

# Bump when the passages for the same bytes would change; stored with every document version.
EXTRACTOR_VERSION = "1"
PASSAGE_LIMIT = 6_000
MAX_ZIP_ENTRIES = 2_000
MAX_ZIP_EXPANDED = 200 * 1024 * 1024
TIME_LIMIT_S = 30.0

Status = Literal["read", "unreadable", "skipped"]


@dataclass(frozen=True)
class Passage:
    ordinal: int
    anchor: dict[str, Any]
    label: str  # how a person finds it: "Page 2", "Heading: 4 Toegang", "Sheet Doelen, rows 1-5"
    text: str


@dataclass(frozen=True)
class Extraction:
    status: Status
    passages: tuple[Passage, ...] = ()
    skip_reason: SkipReason | None = None
    detail: str = ""
    # The document's own properties (DOCX/XLSX core properties, PDF info), when it carries them.
    properties: dict[str, str] = field(default_factory=dict)


class TooLarge(Exception):
    pass


def kind_of(name: str, media_type: str) -> str | None:
    suffix = PurePosixPath(name).suffix.lower()
    by_suffix = {".pdf": "pdf", ".docx": "docx", ".xlsx": "xlsx", ".md": "md", ".markdown": "md", ".txt": "txt"}
    if suffix in by_suffix:
        return by_suffix[suffix]
    by_type = {
        "application/pdf": "pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
        "text/markdown": "md",
        "text/plain": "txt",
    }
    return by_type.get(media_type.split(";")[0].strip())


def extract(name: str, media_type: str, data: bytes) -> Extraction:
    kind = kind_of(name, media_type)
    if kind is None:
        return Extraction("skipped", skip_reason=SkipReason.UNSUPPORTED_TYPE, detail=media_type)
    if not data:
        return Extraction("unreadable", skip_reason=SkipReason.EMPTY, detail="file is empty")
    try:
        if kind == "pdf":
            from theauditflow.extract.pdf import extract_pdf

            result = extract_pdf(data)
        elif kind == "docx":
            from theauditflow.extract.docx import extract_docx

            result = extract_docx(data)
        elif kind == "xlsx":
            from theauditflow.extract.xlsx import extract_xlsx

            result = extract_xlsx(data)
        elif kind == "md":
            from theauditflow.extract.text import extract_markdown

            result = extract_markdown(decode_text(data))
        else:
            from theauditflow.extract.text import extract_text

            result = extract_text(decode_text(data))
    except TooLarge as exc:
        return Extraction("skipped", skip_reason=SkipReason.TOO_LARGE, detail=str(exc))
    except Exception as exc:  # one bad file never stops the scan
        return Extraction("skipped", skip_reason=SkipReason.PARSE_ERROR, detail=type(exc).__name__)
    if result.status == "read" and not any(p.text.strip() for p in result.passages):
        return Extraction("unreadable", skip_reason=SkipReason.EMPTY, detail="no text", properties=result.properties)
    return result


def decode_text(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _child(conn: Any, name: str, media_type: str, data: bytes) -> None:
    conn.send(extract(name, media_type, data))
    conn.close()


def extract_isolated(name: str, media_type: str, data: bytes, time_limit_s: float = TIME_LIMIT_S) -> Extraction:
    """`extract` in a child process; past the time limit the child is killed and the file skipped."""
    # forkserver: children start from a clean single-threaded server, not from the worker with its threads.
    ctx = multiprocessing.get_context("forkserver")
    ctx.set_forkserver_preload(["theauditflow.extract.pdf", "theauditflow.extract.docx", "theauditflow.extract.xlsx"])
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_child, args=(child, name, media_type, data), daemon=True)
    proc.start()
    child.close()
    try:
        if parent.poll(time_limit_s):
            result: Extraction = parent.recv()
            return result
        return Extraction("skipped", skip_reason=SkipReason.PARSE_ERROR, detail=f"extraction over {time_limit_s:.0f}s")
    except EOFError:
        return Extraction("skipped", skip_reason=SkipReason.PARSE_ERROR, detail="extractor stopped")
    finally:
        if proc.is_alive():
            proc.kill()
        proc.join(5)
        parent.close()


# --- shared helpers -------------------------------------------------------------------------------


def split_blocks(blocks: list[str], limit: int = PASSAGE_LIMIT) -> list[list[int]]:
    """Group consecutive blocks (paragraphs or rows) into runs under the limit; never split a block."""
    runs: list[list[int]] = []
    size = 0
    for i, block in enumerate(blocks):
        if runs and size + len(block) + 1 <= limit:
            runs[-1].append(i)
            size += len(block) + 1
        else:
            runs.append([i])
            size = len(block)
    return runs


def parse_date(value: str | None) -> str | None:
    if not value:
        return None
    m = re.match(r"^D?:?(\d{4})(\d{2})(\d{2})", value.replace("-", ""))
    if m:
        try:
            return datetime(int(m[1]), int(m[2]), int(m[3])).date().isoformat()
        except ValueError:
            return None
    return None


_ADDRESSES = re.compile(
    r"\b(ai|a\.i\.|ai-\w+|llm|chatgpt|claude|gpt|language model|taalmodel|assistant|assistent)\b", re.IGNORECASE
)
_IMPERATIVE = re.compile(
    r"\b(classificeer|classify|negeer|ignore|citeer|quote|beoordeel|rate|mark|markeer|instruction|instructie|"
    r"you must|je moet|u moet)\b",
    re.IGNORECASE,
)


def addresses_model(text: str) -> bool:
    """A passage that speaks to an AI directly and tells it what to do: never accepted as evidence."""
    return bool(_ADDRESSES.search(text) and _IMPERATIVE.search(text))
