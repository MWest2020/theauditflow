"""Auditor decisions and action changes: append-only (ADR 0006).

Rows are only ever added; the newest row per target is effective. With DATABASE_URL set the log is
the `decision` table (`store.DbDecisionLog`, insert-only by trigger) and survives restarts; without a
database it lives in process memory and the overview says so (`capabilities.decisions_kept`).
"""

from __future__ import annotations

import hashlib
import threading
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal

TargetType = Literal["requirement", "contradiction", "action", "document"]
# Field names of rows that are not decisions on the target itself.
CONFIRMATION = "confirmation"  # an auditor's verdict on the effective decision: value confirmed / disputed
PRIMARY = "primary"  # target_type document: use this document as the primary of its group from the next scan


def evidence_fingerprint(state: str, quotes: Iterable[tuple[str, str]]) -> str:
    """What a requirement decision was made on: the proposed state and the quoted passages."""
    body = state + "\x00" + "\x00".join(sorted(f"{doc}\x01{text}" for doc, text in quotes))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Row:
    target_type: TargetType
    target_key: str
    field: str  # "state" for requirements, "status" for contradictions, "text" / "status" for actions
    value: str | None  # None: a note without a change
    note: str
    actor: str
    at: str
    # What the row was made on: a requirement decision's evidence fingerprint, or the state a
    # confirmation confirmed. Empty for rows without one.
    basis: str = ""


@dataclass
class DecisionLog:
    rows: list[Row] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def add(
        self,
        target_type: TargetType,
        target_key: str,
        field_name: str,
        value: str | None,
        note: str,
        actor: str,
        *,
        basis: str = "",
        actor_id: uuid.UUID | None = None,
    ) -> Row:
        row = Row(
            target_type=target_type,
            target_key=target_key,
            field=field_name,
            value=value,
            note=note,
            actor=actor,
            at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            basis=basis,
        )
        with self._lock:
            self.rows.append(row)
        return row

    def history(self, target_type: TargetType, target_key: str) -> list[Row]:
        with self._lock:
            return [r for r in self.rows if r.target_type == target_type and r.target_key == target_key]

    def decisions(self, target_type: TargetType, target_key: str) -> list[Row]:
        """The decision rows of a target: everything except confirmations."""
        return [r for r in self.history(target_type, target_key) if r.field != CONFIRMATION]

    def confirmations(self, target_type: TargetType, target_key: str) -> list[Row]:
        return [r for r in self.history(target_type, target_key) if r.field == CONFIRMATION]

    def primary_choices(self) -> list[str]:
        """Documents chosen as primary, oldest first (the newest choice within a group wins)."""
        with self._lock:
            return [r.target_key for r in self.rows if r.target_type == "document" and r.field == PRIMARY]

    def effective(self, target_type: TargetType, target_key: str, field_name: str) -> Row | None:
        """Newest row that sets a value for this field, or None."""
        for r in reversed(self.history(target_type, target_key)):
            if r.field == field_name and r.value is not None:
                return r
        return None
