"""Quote verification (ADR 0005): a quote counts only when code finds it literally in its passage.

Normalisation `N`: Unicode NFKC; remove soft hyphens and zero-width characters; typographic quotes and
dashes to ASCII; join a word hyphenated across a line break; collapse whitespace runs to one space;
trim. No case folding. `N` keeps a map from normalised offsets back to original offsets, so the text
that is stored and shown is always the passage's own slice, never the model's string.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

MIN_QUOTE_CHARS = 20
MAX_QUOTE_CHARS = 600

_REMOVE = {"\u00ad", "\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"}
_ASCII = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
    "\u2032": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u201f": '"',
    "\u2033": '"',
    "\u00ab": '"',
    "\u00bb": '"',
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
}


@dataclass(frozen=True)
class Normalised:
    text: str
    starts: tuple[int, ...]  # original start offset of each normalised character
    ends: tuple[int, ...]  # original end offset (exclusive) of each normalised character

    def original_span(self, start: int, end: int) -> tuple[int, int]:
        return self.starts[start], self.ends[end - 1]


def _chunks(text: str) -> list[tuple[str, int, int]]:
    """Split into base character plus following combining marks, so NFKC can compose them. Removed
    characters (soft hyphen, zero-width) are dropped first, so they cannot separate a letter from its
    accent (found by the property tests: "A", soft hyphen, combining acute)."""
    kept = [(ch, i) for i, ch in enumerate(text) if ch not in _REMOVE]
    out: list[tuple[str, int, int]] = []
    k = 0
    while k < len(kept):
        m = k + 1
        while m < len(kept) and unicodedata.combining(kept[m][0]):
            m += 1
        out.append(("".join(ch for ch, _ in kept[k:m]), kept[k][1], kept[m - 1][1] + 1))
        k = m
    return out


def normalise(text: str) -> Normalised:
    chars: list[tuple[str, int, int]] = []
    for piece_in, a, b in _chunks(text):
        piece = unicodedata.normalize("NFKC", piece_in)
        for ch in piece:
            if ch in _REMOVE:
                continue
            chars.append((_ASCII.get(ch, ch), a, b))

    # Join a word hyphenated across a line break: "infor-\n  matie" -> "informatie".
    joined: list[tuple[str, int, int]] = []
    i = 0
    while i < len(chars):
        ch = chars[i][0]
        if ch == "-" and joined and joined[-1][0].isalpha():
            j = i + 1
            saw_newline = False
            while j < len(chars) and chars[j][0].isspace():
                saw_newline = saw_newline or chars[j][0] in "\n\r\u2028\u2029"
                j += 1
            if saw_newline and j < len(chars) and chars[j][0].isalpha():
                i = j
                continue
        joined.append(chars[i])
        i += 1

    # Collapse whitespace runs to one space, then trim.
    out: list[tuple[str, int, int]] = []
    for ch, a, b in joined:
        if ch.isspace():
            if out and out[-1][0] == " ":
                out[-1] = (" ", out[-1][1], b)
                continue
            out.append((" ", a, b))
        else:
            out.append((ch, a, b))
    while out and out[0][0] == " ":
        out.pop(0)
    while out and out[-1][0] == " ":
        out.pop()

    return Normalised(
        text="".join(c for c, _, _ in out),
        starts=tuple(a for _, a, _ in out),
        ends=tuple(b for _, _, b in out),
    )


@dataclass(frozen=True)
class VerifiedQuote:
    start: int
    end: int
    text: str  # the passage's own characters


def verify_quote(passage_text: str, quote_text: str) -> VerifiedQuote | None:
    """Return the passage slice for a quote, or None when it is not literally there."""
    nq = normalise(quote_text).text
    if not MIN_QUOTE_CHARS <= len(nq) <= MAX_QUOTE_CHARS:
        return None
    np_ = normalise(passage_text)
    at = np_.text.find(nq)
    if at < 0:
        return None
    start, end = np_.original_span(at, at + len(nq))
    return VerifiedQuote(start=start, end=end, text=passage_text[start:end])
