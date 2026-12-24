"""Read the requirement structure out of a customer's own norm document (bring your own standard).

The customer uploads the standard they hold a licence for (PDF, DOCX, XLSX, Markdown or plain text).
This module finds its requirements: the number, a title, the requirement text and the section it sits
in. It is deterministic: no model reads the norm document during the import, so an import costs no
tokens and gives the same list for the same bytes. The customer reviews the list before it is used.

How a requirement is found:

- **Numbered lines.** A line that starts with a clause number (`5.2`, `A.5.1`, `REQ-04`, `ORG.3`,
  `Article 7`, `Art. 7 lid 2` is read as `7`) opens an entry; the lines after it, up to the next number
  or heading, are its text. A number that is the start of other numbers (`5` before `5.1`, `5.2`) is a
  section: its title becomes the theme of the requirements under it.
- **Tables.** Rows of a spreadsheet or of a table in a Word document: a header row names the columns
  (number, title, text, theme, in English or Dutch); without one, the first cell is the number, the
  second the title and the rest the text.
- **Not requirements.** Tables of contents (dotted leaders with a page number) are skipped; sections
  such as scope, normative references, terms and definitions, foreword and introduction are listed but
  switched off, so the customer sees them and can switch one on.

Nothing here writes to disk or keeps the upload; the caller stores only the reviewed list.
"""

from __future__ import annotations

import contextlib
import hashlib
import multiprocessing
import re
import resource
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from theauditflow.extract import decode_text, extract, extract_isolated, kind_of

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_REQUIREMENTS = 1_000
MAX_TEXT = 4_000
MAX_LABEL = 80
MAX_THEME = 60
MAX_CLAUSE = 24

_ID = r"(?:[A-Z]{1,6}[-.]?)?\d{1,3}(?:[.\-]\d{1,3}){0,5}[a-z]?"
_KEYWORD = r"(?i:clause|article|art\.?|artikel|requirement|req\.?|eis|norm|control|maatregel|section|§)"
CLAUSE_LINE = re.compile(rf"^(?:{_KEYWORD}\s*)?(?P<id>{_ID})(?:[.):]\s*|\s+[-\u2013\u2014:]?\s*)(?P<rest>\S.*)$")
ID_ONLY = re.compile(rf"^(?:{_KEYWORD}\s*)?(?P<id>{_ID})[.):]?$")
MAX_LINE = 2_000  # characters per line before any pattern runs: bounds the work per line
MAX_ENTRIES = 5 * MAX_REQUIREMENTS  # numbered lines read before the import stops
TIME_LIMIT_S = 30.0
_PAGE_NO = re.compile(r"\d{1,4}$")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]")
_BULLET = re.compile(r"^\s*(?:[-*+•]|\d+[.)](?=\s+\D))\s+")
_EMPHASIS = re.compile(r"(\*\*|__|\*|_)(.+?)\1")
_SENTENCE_END = re.compile(r"[.;:!?]$")
# Sections that describe the standard rather than require something of the organisation.
_NOT_REQUIREMENT = re.compile(
    r"^(scope|normative references?|terms( and definitions)?|definitions|foreword|introduction|preface|"
    r"bibliography|annex(es)?|toepassingsgebied|onderwerp en toepassingsgebied|normatieve verwijzingen?|"
    r"termen( en definities)?|definities|begrippen|voorwoord|inleiding|literatuur|bijlagen?)\b",
    re.IGNORECASE,
)
_DOCUMENTED = re.compile(
    r"\b(document(?:ed|s)?|record(?:s|ed)?|written|in writing|register|logbook|evidence|retain(?:ed)?|"
    r"vastgelegd|vastleggen|gedocumenteerd|documenteren|schriftelijk|registratie|registreren|bewaard|"
    r"bewaren|verslag|vastlegging|(?:legt|leggen)\b(?:\s+\S+){0,10}?\s+vast)\b",
    re.IGNORECASE,
)
_HEADER_CELLS = {
    "clause": re.compile(
        r"^(id|nr\.?|no\.?|number|nummer|clause|ref(erence)?|code|artikel|article|eis-?id|control)$", re.I
    ),
    "label": re.compile(r"^(title|titel|name|naam|label|onderwerp|subject|heading)$", re.I),
    "text": re.compile(r"^(text|tekst|requirement|eis|omschrijving|description|beschrijving|norm|control text)$", re.I),
    "theme": re.compile(r"^(theme|thema|domain|domein|category|categorie|chapter|hoofdstuk|section|sectie)$", re.I),
}


class ImportFailed(Exception):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code, self.detail = code, detail


@dataclass(frozen=True)
class DraftRequirement:
    clause: str
    theme: str
    label: str
    text: str
    documented_information_required: bool
    included: bool = True


@dataclass(frozen=True)
class ImportResult:
    name: str  # a proposed name for the standard: the document's title or its file name
    kind: str  # md, txt, docx, pdf, xlsx
    sha256: str
    requirements: tuple[DraftRequirement, ...]
    notes: tuple[str, ...] = ()


@dataclass
class _Line:
    text: str
    heading: bool = False
    cells: tuple[str, ...] | None = None  # a table row


@dataclass
class _Entry:
    clause: str
    rest: str
    heading: bool
    theme_hint: str
    body: list[str] = field(default_factory=list)


def import_standard(name: str, media_type: str, data: bytes, isolated: bool = True) -> ImportResult:
    """The draft requirement list of one uploaded norm document. Raises ImportFailed with a code.
    In-process; the API and the CLI call `import_isolated`, which runs this in a child process."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise ImportFailed("too_large", f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    kind = kind_of(name, media_type)
    if kind is None:
        raise ImportFailed("unsupported_type", "Upload a PDF, DOCX, XLSX, Markdown or text file.")
    if not data:
        raise ImportFailed("empty", "The file is empty.")
    lines = _lines(kind, name, media_type, data, isolated=isolated)
    reqs, notes = parse_lines(lines)
    if not reqs:
        raise ImportFailed(
            "no_requirements",
            "No numbered requirements were found. Each requirement needs a number at the start of its line "
            "(for example 5.2 or REQ-04), or a table with a number column.",
        )
    if len(reqs) > MAX_REQUIREMENTS:
        raise ImportFailed("too_many", f"More than {MAX_REQUIREMENTS} requirements; split the standard.")
    title = next((ln.text for ln in lines if ln.heading and not CLAUSE_LINE.match(ln.text)), "")
    proposed = _cut(title or PurePosixPath(name).stem, 120)
    return ImportResult(proposed, kind, hashlib.sha256(data).hexdigest(), tuple(reqs), tuple(notes))


def _md_heading(raw: str) -> str | None:
    """The text of a Markdown heading line (`# Title ##`), without a pattern that could backtrack."""
    level = len(raw) - len(raw.lstrip("#"))
    if not 1 <= level <= 6 or raw[level : level + 1] not in (" ", "\t"):
        return None
    return raw[level:].strip().rstrip("#").strip()


def _is_toc(text: str) -> bool:
    """A contents line: a title, a run of dots and a page number."""
    m = _PAGE_NO.search(text)
    return m is not None and text[: m.start()].rstrip().endswith(("...", "\u2026\u2026"))


def _lines(kind: str, name: str, media_type: str, data: bytes, isolated: bool = True) -> list[_Line]:
    if kind in ("md", "txt"):
        out: list[_Line] = []
        for raw in decode_text(data).splitlines():
            raw = raw[:MAX_LINE]
            heading = _md_heading(raw) if kind == "md" else None
            if heading is not None:
                out.append(_Line(_plain(heading), heading=True))
            elif "|" in raw and kind == "md" and raw.strip().startswith("|"):
                cells = tuple(_plain(c) for c in raw.strip().strip("|").split("|"))
                if not all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in cells if c.strip()):
                    out.append(_Line(" ".join(cells), cells=cells))
            else:
                out.append(_Line(_plain(raw)))
        return out
    got = extract_isolated(name, media_type, data) if isolated else extract(name, media_type, data)
    if got.status != "read":
        raise ImportFailed("unreadable", f"The file could not be read ({got.detail or got.status}).")
    out = []
    last_heading: list[str] = []
    for p in got.passages:
        heading = p.anchor.get("heading") if isinstance(p.anchor, dict) else None
        if isinstance(heading, list) and heading and heading != last_heading:
            same = 0
            while same < min(len(heading), len(last_heading)) and heading[same] == last_heading[same]:
                same += 1
            out += [_Line(_plain(str(h)), heading=True) for h in heading[same:]]  # every new level, in order
            last_heading = list(heading)
        for chunk in (c[:MAX_LINE] for c in p.text.split("\n")):
            if kind in ("xlsx", "docx") and "\t" in chunk:
                cells = tuple(_plain(c) for c in chunk.split("\t"))
                out.append(_Line(" ".join(c for c in cells if c), cells=cells))
            else:
                out.append(_Line(_plain(chunk)))
    return out


def _plain(text: str) -> str:
    text = _CONTROL.sub("", text[:MAX_LINE])
    text = _BULLET.sub("", text.strip())
    text = _EMPHASIS.sub(r"\2", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_lines(lines: list[_Line]) -> tuple[list[DraftRequirement], list[str]]:
    entries: list[_Entry] = []
    notes: list[str] = []
    current: _Entry | None = None
    heading_theme = ""
    columns: dict[str, int] | None = None
    toc = 0
    for ln in lines:
        text = ln.text
        if not text:
            continue
        if ln.cells is not None:
            got = _header(ln.cells)
            if got is not None:
                columns = got
                current = None
                continue
            row = _row(ln.cells, columns, heading_theme)
            if row is not None:
                entries.append(row)
                current = None
                continue
        if len(entries) > MAX_ENTRIES:
            raise ImportFailed("too_many", f"More than {MAX_REQUIREMENTS} requirements; split the standard.")
        if _is_toc(text) and CLAUSE_LINE.match(text):
            toc += 1
            continue
        m = CLAUSE_LINE.match(text)
        only = ID_ONLY.match(text) if m is None else None
        if m is not None and _plausible(m["id"], m["rest"], ln.heading):
            current = _Entry(m["id"].rstrip("."), m["rest"].strip(), ln.heading, heading_theme)
            entries.append(current)
            continue
        if only is not None and ln.heading:
            current = _Entry(only["id"].rstrip("."), "", True, heading_theme)
            entries.append(current)
            continue
        if ln.heading:
            heading_theme = text
            current = None
            continue
        if current is not None:
            current.body.append(text)
    if toc:
        notes.append(f"{toc} table-of-contents line(s) skipped")
    return _requirements(entries, notes), notes


def _plausible(clause: str, rest: str, heading: bool) -> bool:
    """A bare number ('3 people') opens an entry only as a heading or before a short title."""
    if not re.fullmatch(r"\d{1,3}", clause):
        return True
    return heading or (len(rest) <= 80 and not _SENTENCE_END.search(rest) and rest[:1].isupper())


def _header(cells: tuple[str, ...]) -> dict[str, int] | None:
    found: dict[str, int] = {}
    for i, c in enumerate(cells):
        for col, pat in _HEADER_CELLS.items():
            if col not in found and pat.match(c.strip()):
                found[col] = i
    return found if "clause" in found and ("text" in found or "label" in found) else None


def _row(cells: tuple[str, ...], columns: dict[str, int] | None, theme: str) -> _Entry | None:
    def cell(col: str) -> str:
        i = (columns or {}).get(col)
        return cells[i].strip() if i is not None and i < len(cells) else ""

    if columns is not None:
        clause, label, text, own_theme = cell("clause"), cell("label"), cell("text"), cell("theme")
    else:
        rest = [c for c in cells[1:] if c.strip()]
        clause, own_theme = cells[0].strip() if cells else "", ""
        label = rest[0] if len(rest) > 1 else ""
        text = " ".join(rest[1:]) if len(rest) > 1 else (rest[0] if rest else "")
    if not ID_ONLY.match(clause):
        return None
    entry = _Entry(ID_ONLY.match(clause)["id"].rstrip("."), label, False, own_theme or theme)  # type: ignore[index]
    if text:
        entry.body.append(text)
    return entry


def _prefixes(clause: str) -> list[str]:
    """Every proper prefix of a clause number that ends where a `.` or `-` begins: 5.2.1 -> 5, 5.2."""
    return [clause[:i] for i, ch in enumerate(clause) if ch in ".-" and i > 0]


def _requirements(entries: list[_Entry], notes: list[str]) -> list[DraftRequirement]:
    clauses = {e.clause for e in entries}
    parents = {p for c in clauses for p in _prefixes(c)} & clauses
    titles = {e.clause: e.rest for e in entries if e.clause in parents}
    by_clause: dict[str, DraftRequirement] = {}
    for e in entries:
        if e.clause in parents:
            continue
        chain = [p for p in _prefixes(e.clause) if p in parents]
        nearest = max(chain, key=len) if chain else None
        top = min(chain, key=len) if chain else e.clause
        theme = titles.get(nearest, "") if nearest else ""
        theme = theme or e.theme_hint or "General"
        body = " ".join(e.body).strip()
        if body:
            label, text = e.rest, body
        else:
            text = e.rest
            label = e.rest
        if not text or len(text) < 10:
            continue
        if not label:
            label = text
        top_title = titles.get(top, e.rest if top == e.clause else "")
        included = not (_NOT_REQUIREMENT.match(top_title or "") or _NOT_REQUIREMENT.match(e.rest or ""))
        if len(text) > MAX_TEXT:
            notes.append(f"{e.clause}: text cut at {MAX_TEXT} characters")
        req = DraftRequirement(
            clause=_cut(e.clause, MAX_CLAUSE, words=False),
            theme=_fit(f"{nearest} {theme}" if nearest and theme != "General" else theme, MAX_THEME),
            label=_fit(label, MAX_LABEL),
            text=_cut(text, MAX_TEXT),
            documented_information_required=bool(_DOCUMENTED.search(text)),
            included=included,
        )
        old = by_clause.get(req.clause)
        if old is not None:
            notes.append(f"{req.clause}: found twice; the longer text is kept")
            if len(old.text) >= len(req.text):
                continue
        by_clause[req.clause] = req
    return list(by_clause.values())


def _cut(text: str, limit: int, words: bool = True) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if words and " " in cut[limit // 2 :]:
        cut = cut[: cut.rindex(" ")]
    return cut.rstrip(" ,;:") + "…"


def _fit(text: str, limit: int) -> str:
    """At least three characters, at most `limit`, no trailing full stop (a short name, not a sentence)."""
    text = _cut(text.rstrip("."), limit)
    return text if len(text) >= 3 else "General"


def _child(conn: Any, name: str, media_type: str, data: bytes) -> None:
    with contextlib.suppress(ValueError, OSError):  # at most 1 GB of memory for one upload
        resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
    try:
        conn.send(import_standard(name, media_type, data, isolated=False))
    except ImportFailed as exc:
        conn.send(("failed", exc.code, exc.detail))
    except Exception as exc:  # a hostile file never takes the API down
        conn.send(("failed", "unreadable", f"The file could not be read ({type(exc).__name__})."))
    conn.close()


def import_isolated(name: str, media_type: str, data: bytes, time_limit_s: float = TIME_LIMIT_S) -> ImportResult:
    """`import_standard` in a child process with a time limit, as extraction does (ADR 0009): a hostile
    upload cannot hold the API's process, its threads or the interpreter lock."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise ImportFailed("too_large", f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    ctx = multiprocessing.get_context("forkserver")
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_child, args=(child, name, media_type, data), daemon=True)
    proc.start()
    child.close()
    try:
        if not parent.poll(time_limit_s):
            raise ImportFailed("too_slow", f"Reading the file took longer than {time_limit_s:.0f} seconds.")
        got = parent.recv()
    except EOFError:
        raise ImportFailed("unreadable", "The file could not be read.") from None
    finally:
        if proc.is_alive():
            proc.kill()
        proc.join(5)
        parent.close()
    if isinstance(got, tuple):
        raise ImportFailed(got[1], got[2])
    result: ImportResult = got
    return result
