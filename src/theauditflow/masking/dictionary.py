"""Layer 1: the workspace's own dictionary (ADR 0014). Literal terms and patterns the customer enters
(customer and supplier names, internal system names, project codes), always replaced.

Patterns are compiled by RE2, a linear-time engine, so no pattern can hang the worker, and are capped in
length. A literal term is escaped and compiled the same way.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import re2  # type: ignore[import-untyped]

MAX_TERM = 200
MAX_ENTRIES = 500


class DictionaryError(ValueError):
    pass


@dataclass(frozen=True)
class DictEntry:
    id: int
    term: str
    kind: str  # placeholder type: ORG, SYSTEM, PROJECT, PERSON or one the customer names
    pattern: bool = False
    case_sensitive: bool = False
    whole_word: bool = True


def compile_entry(e: DictEntry) -> Any:
    if not e.term.strip() or len(e.term) > MAX_TERM:
        raise DictionaryError(f"a term must be 1 to {MAX_TERM} characters")
    body = e.term if e.pattern else re2.escape(e.term.strip())
    if e.whole_word:
        body = rf"(?:^|\b){body}(?:\b|$)" if not e.pattern else rf"\b(?:{body})\b"
    opts = re2.Options()
    opts.case_sensitive = e.case_sensitive
    opts.max_mem = 8 << 20
    opts.never_capture = False
    try:
        return re2.compile(body, opts)
    except re2.error as exc:
        raise DictionaryError(f"not a valid pattern: {exc}") from None


class Dictionary:
    def __init__(self, entries: list[DictEntry]) -> None:
        if len(entries) > MAX_ENTRIES:
            raise DictionaryError(f"at most {MAX_ENTRIES} entries")
        self.entries = entries
        self._compiled = [(e, compile_entry(e)) for e in entries]

    def find(self, text: str) -> list[tuple[str, int, int, int]]:
        """Every hit as (type, start, end, entry id). Empty matches are ignored."""
        out: list[tuple[str, int, int, int]] = []
        for e, rx in self._compiled:
            for m in rx.finditer(text):
                if m.end() > m.start():
                    out.append((e.kind, m.start(), m.end(), e.id))
        return out
