"""The workspace's masking settings in PostgreSQL (migration 0011): the owner's on/off choice, the
dictionary and never-mask list (append-only, removal marks a row), and the recogniser's spans per text
hash and detector version. Audit-log events name the entry id, never the term."""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from theauditflow.db import Database, Tx, jsonb
from theauditflow.masking.detector import Detector, Found
from theauditflow.masking.dictionary import MAX_ENTRIES, DictEntry, Dictionary, DictionaryError, compile_entry
from theauditflow.masking.placeholders import TYPE_NAME

LISTS = ("dictionary", "never_mask")


@dataclass(frozen=True)
class Entry:
    id: int
    list: str
    term: str
    kind: str
    pattern: bool
    case_sensitive: bool
    whole_word: bool
    created_by: str
    created_at: str

    def as_dict_entry(self) -> DictEntry:
        return DictEntry(self.id, self.term, self.kind, self.pattern, self.case_sensitive, self.whole_word)


def is_enabled(db: Database, ws: uuid.UUID) -> bool:
    with db.global_tx() as conn:
        row = conn.execute("select masking from workspace where id = %s", [ws]).fetchone()
    return bool(row and row["masking"] == "on")


def set_enabled(db: Database, ws: uuid.UUID, on: bool) -> None:
    with db.global_tx() as conn:
        conn.execute("update workspace set masking = %s where id = %s", ["on" if on else "off", ws])


def _entry(r: dict[str, Any]) -> Entry:
    return Entry(
        int(r["id"]),
        r["list"],
        r["term"],
        r["kind"],
        bool(r["pattern"]),
        bool(r["case_sensitive"]),
        bool(r["whole_word"]),
        r["created_by"],
        r["created_at"].strftime("%Y-%m-%dT%H:%M:%SZ"),
    )


def entries(tx: Tx, ids: Sequence[int] | None = None) -> list[Entry]:
    """The active entries, or, with `ids`, exactly those (also removed ones: a scan's own version)."""
    if ids is None:
        rows = tx.all(
            "select * from masking_entry where workspace_id = %(ws)s and removed_at is null order by id",
        )
    else:
        rows = tx.all(
            "select * from masking_entry where workspace_id = %(ws)s and id = any(%(ids)s) order by id",
            {"ids": list(ids)},
        )
    return [_entry(r) for r in rows]


def version(tx: Tx) -> int:
    """Grows with every change (an entry added or removed)."""
    row = tx.one(
        "select count(*) + count(removed_at) as v from masking_entry where workspace_id = %(ws)s",
    )
    return int(row["v"]) if row else 0


def add_entry(
    tx: Tx, lst: str, term: str, kind: str, pattern: bool, case_sensitive: bool, whole_word: bool, by: str
) -> Entry:
    if lst not in LISTS:
        raise DictionaryError("unknown list")
    term = term.strip()
    if not term or len(term) > 200:
        raise DictionaryError("a term must be 1 to 200 characters")
    if lst == "dictionary":
        if not TYPE_NAME.match(kind):
            raise DictionaryError("a type is one word in capitals, such as ORG, SYSTEM, PROJECT or PERSON")
        compile_entry(DictEntry(0, term, kind, pattern, case_sensitive, whole_word))
    else:
        kind, pattern, case_sensitive, whole_word = "", False, False, True
    row = tx.one(
        "select count(*) as n from masking_entry where workspace_id = %(ws)s and removed_at is null and list = %(l)s",
        {"l": lst},
    )
    if row and int(row["n"]) >= MAX_ENTRIES:
        raise DictionaryError(f"at most {MAX_ENTRIES} entries per list")
    got = tx.one(
        "insert into masking_entry (workspace_id, list, term, kind, pattern, case_sensitive, whole_word, created_by) "
        "values (%(ws)s, %(l)s, %(t)s, %(k)s, %(p)s, %(c)s, %(w)s, %(by)s) returning *",
        {"l": lst, "t": term, "k": kind, "p": pattern, "c": case_sensitive, "w": whole_word, "by": by},
    )
    assert got is not None
    return _entry(got)


def remove_entry(tx: Tx, entry_id: int, by: str) -> bool:
    n = tx.execute(
        "update masking_entry set removed_at = now(), removed_by = %(by)s where workspace_id = %(ws)s "
        "and id = %(id)s and removed_at is null",
        {"id": entry_id, "by": by},
    )
    return n > 0


def dictionary_of(found: Sequence[Entry]) -> Dictionary:
    return Dictionary([e.as_dict_entry() for e in found if e.list == "dictionary"])


def never_of(found: Sequence[Entry]) -> list[str]:
    return [e.term for e in found if e.list == "never_mask"]


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cached_spans(tx: Tx, text: str, detector_version: str) -> list[Found] | None:
    row = tx.one(
        "select spans from masking_detection where workspace_id = %(ws)s and text_sha256 = %(h)s "
        "and detector_version = %(v)s",
        {"h": text_hash(text), "v": detector_version},
    )
    if row is None:
        return None
    return [Found(str(k), int(a), int(b)) for k, a, b in row["spans"]]


def store_spans(tx: Tx, text: str, detector_version: str, spans: Sequence[Found]) -> None:
    tx.execute(
        "insert into masking_detection (workspace_id, text_sha256, detector_version, spans) "
        "values (%(ws)s, %(h)s, %(v)s, %(s)s) on conflict do nothing",
        {"h": text_hash(text), "v": detector_version, "s": jsonb([[f.kind, f.start, f.end] for f in spans])},
    )


def detect(db: Database, ws: uuid.UUID, detector: Detector, text: str) -> list[Found]:
    """The recogniser's spans for a text: from the cache, or asked and then kept (offsets and types only)."""
    with db.tx(ws) as tx:
        got = cached_spans(tx, text, detector.version)
    if got is not None:
        return got
    found = detector.detect(text)
    with db.tx(ws) as tx:
        store_spans(tx, text, detector.version, found)
    return found
