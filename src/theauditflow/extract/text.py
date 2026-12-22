"""Markdown (sections under headings) and plain text (paragraph blocks), with line anchors."""

from __future__ import annotations

import re

from theauditflow.extract import Extraction, Passage, split_blocks

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def _blocks(lines: list[tuple[int, str]]) -> list[tuple[int, int, str]]:
    """Paragraph blocks (start line, end line, text) separated by blank lines; line numbers 1-based."""
    out: list[tuple[int, int, str]] = []
    cur: list[tuple[int, str]] = []
    for no, line in [*lines, (0, "")]:
        if line.strip():
            cur.append((no, line.rstrip()))
        elif cur:
            out.append((cur[0][0], cur[-1][0], "\n".join(t for _, t in cur)))
            cur = []
    return out


def _passages_from_blocks(
    blocks: list[tuple[int, int, str]], start_ordinal: int, heading: list[str] | None
) -> list[Passage]:
    out: list[Passage] = []
    for run in split_blocks([b[2] for b in blocks]):
        first, last = blocks[run[0]], blocks[run[-1]]
        lines = [first[0], last[1]]
        anchor: dict[str, object] = {"lines": lines}
        if heading:
            anchor["heading"] = heading
            label = f"Heading: {heading[-1]}"
        else:
            label = f"Lines {lines[0]}-{lines[1]}" if lines[0] != lines[1] else f"Line {lines[0]}"
        out.append(Passage(start_ordinal + len(out), anchor, label, "\n\n".join(blocks[i][2] for i in run)))
    return out


def extract_text(text: str) -> Extraction:
    lines = list(enumerate(text.splitlines(), start=1))
    blocks = _blocks(lines)
    passages: list[Passage] = []
    for block in blocks:  # one passage per paragraph block keeps line anchors precise
        passages += _passages_from_blocks([block], len(passages), None)
    return Extraction("read", tuple(passages))


def extract_markdown(text: str) -> Extraction:
    path: list[str] = []
    sections: list[tuple[list[str], list[tuple[int, str]]]] = [([], [])]
    for no, line in enumerate(text.splitlines(), start=1):
        m = HEADING.match(line)
        if m:
            level = len(m[1])
            path = [*path[: level - 1], m[2]]
            sections.append((list(path), []))
        else:
            sections[-1][1].append((no, line))
    passages: list[Passage] = []
    for heading, body in sections:
        blocks = _blocks(body)
        if blocks:
            passages += _passages_from_blocks(blocks, len(passages), heading or None)
    return Extraction("read", tuple(passages))
