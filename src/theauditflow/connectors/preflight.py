"""`theauditflow preflight`: check and list every configured source; read content only on request."""

from __future__ import annotations

import hashlib
import sys
from collections.abc import Callable, Sequence
from typing import TextIO

from theauditflow.connectors.base import Connector, Entry
from theauditflow.connectors.inventory import SourceReport, run_source


def preflight(connectors: Sequence[Connector], *, fetch_sample: bool = False, out: TextIO | None = None) -> int:
    """Print counts, skip reasons and warnings per source. Exit 1 when no source or any source fails."""
    out = out or sys.stdout
    if not connectors:
        print("preflight: no source is configured", file=out)
        return 1
    failed = 0
    for connector in connectors:
        samples: list[tuple[Entry, bytes]] = []
        report = run_source(connector, fetch_limit=1 if fetch_sample else 0, on_document=_collect(samples))
        _print(connector, report, samples, out)
        failed += report.failed
    print(f"preflight: {len(connectors) - failed} of {len(connectors)} sources ok", file=out)
    return 1 if failed else 0


def _collect(into: list[tuple[Entry, bytes]]) -> Callable[[Entry, bytes], None]:
    return lambda entry, data: into.append((entry, data))


def _print(connector: Connector, r: SourceReport, samples: list[tuple[Entry, bytes]], out: TextIO) -> None:
    label = getattr(connector, "label", "")
    check = r.check
    if r.stopped is not None:
        status = f"FAILED ({r.stopped})"
    elif check is not None and check.can_write:
        status = "ok; account could write (this client cannot)"
    else:
        status = "ok; account cannot write"
    print(f"{r.kind} {label}: {status}", file=out)
    reasons = ", ".join(f"{reason} {n}" for reason, n in sorted(r.skipped.items()))
    print(
        f"  seen {r.seen}, readable {r.not_fetched + r.read}, read {r.read}, skipped {r.skipped_total}"
        + (f" ({reasons})" if reasons else ""),
        file=out,
    )
    for warning in r.warnings:
        print(f"  warning: {warning}", file=out)
    for entry in r.first_entries:
        size = f"{entry.size} B" if entry.size is not None else "size unknown"
        skip = f"  skipped: {entry.skip}" if entry.skip else ""
        print(f"    {entry.path}  {entry.media_type}  {size}{skip}", file=out)
    for entry, data in samples:
        digest = hashlib.sha256(data).hexdigest()[:16]
        print(f"  sample read: {entry.path} ({len(data)} bytes, sha256 {digest}...)", file=out)
