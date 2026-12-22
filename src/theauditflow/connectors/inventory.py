"""Run one source through the contract and count what was seen, read and skipped per reason.

Connector-agnostic: it knows only `check`, `list` and `fetch`, so a new connector needs no change here.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field

from theauditflow.connectors.base import (
    CheckResult,
    Connector,
    Entry,
    FetchFailed,
    SkipReason,
    SourceStopped,
    StopCode,
)

NOTHING_READ_WARNING = "source reachable but no document was read"


@dataclass
class SourceReport:
    kind: str
    check: CheckResult | None = None
    seen: int = 0
    read: int = 0
    not_fetched: int = 0  # listed and readable, but not fetched in this run (preflight)
    skipped: Counter[SkipReason] = field(default_factory=Counter)
    warnings: list[str] = field(default_factory=list)
    stopped: StopCode | None = None
    first_entries: list[Entry] = field(default_factory=list)
    names: list[str] = field(default_factory=list)  # every listed entry's path, for the expected-file check

    @property
    def skipped_total(self) -> int:
        return sum(self.skipped.values())

    @property
    def failed(self) -> bool:
        return self.stopped is not None


def run_source(
    connector: Connector,
    *,
    fetch_limit: int | None = None,
    on_document: Callable[[Entry, bytes], None] | None = None,
    keep_first: int = 10,
) -> SourceReport:
    """Check, list and fetch. `fetch_limit=None` reads everything, `0` reads nothing (metadata only).

    Afterwards `seen == read + skipped_total + not_fetched` holds, also when the source stopped.
    """
    report = SourceReport(kind=connector.kind)
    report.check = check = connector.check()
    report.warnings.extend(check.warnings)
    if not check.ok:
        report.stopped = check.error or StopCode.ROOT_NOT_VISIBLE
        return report
    fetched = 0
    try:
        for entry in connector.list():
            report.seen += 1
            report.names.append(entry.path)
            if len(report.first_entries) < keep_first:
                report.first_entries.append(entry)
            if entry.skip is not None:
                report.skipped[entry.skip] += 1
                continue
            if fetch_limit is not None and fetched >= fetch_limit:
                report.not_fetched += 1
                continue
            fetched += 1
            try:
                data = connector.fetch(entry)
            except FetchFailed as exc:
                report.skipped[exc.reason] += 1
                continue
            report.read += 1
            if on_document is not None:
                on_document(entry, data)
    except SourceStopped as stop:
        report.stopped = stop.code
        return report
    if fetch_limit is None and report.read == 0:
        report.warnings.append(NOTHING_READ_WARNING)
    return report
