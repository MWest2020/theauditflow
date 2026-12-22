"""Auditor decisions and action changes: append-only (ADR 0006).

Rows are only ever added; the newest row per target is effective. With DATABASE_URL set the log is
the `decision` table (`store.DbDecisionLog`, insert-only by trigger) and survives restarts; without a
database it lives in process memory and the overview says so (`capabilities.decisions_kept`).
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal

TargetType = Literal["requirement", "contradiction", "action"]


@dataclass(frozen=True)
class Row:
    target_type: TargetType
    target_key: str
    field: str  # "state" for requirements, "status" for contradictions, "text" / "status" for actions
    value: str | None  # None: a note without a change
    note: str
    actor: str
    at: str


@dataclass
class DecisionLog:
    rows: list[Row] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def add(
        self, target_type: TargetType, target_key: str, field_name: str, value: str | None, note: str, actor: str
    ) -> Row:
        row = Row(
            target_type=target_type,
            target_key=target_key,
            field=field_name,
            value=value,
            note=note,
            actor=actor,
            at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        with self._lock:
            self.rows.append(row)
        return row

    def history(self, target_type: TargetType, target_key: str) -> list[Row]:
        with self._lock:
            return [r for r in self.rows if r.target_type == target_type and r.target_key == target_key]

    def effective(self, target_type: TargetType, target_key: str, field_name: str) -> Row | None:
        """Newest row that sets a value for this field, or None."""
        for r in reversed(self.history(target_type, target_key)):
            if r.field == field_name and r.value is not None:
                return r
        return None
