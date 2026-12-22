"""`theauditflow preflight`: check and list every configured source; read content only on request."""

from __future__ import annotations

import hashlib
import sys
from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib import Path
from typing import TextIO

import yaml

from theauditflow.connectors.base import Connector, Entry
from theauditflow.connectors.inventory import SourceReport, run_source


def expected_files(path: Path) -> dict[str, set[str]]:
    """The demo placement (demo-evaluation spec): file names per source, from `expected.yaml`."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    out: dict[str, set[str]] = {}
    for rel in raw["files"].values():
        source, name = str(rel).split("/", 1)
        out.setdefault(source, set()).add(name)
    return out


def expected_key(connector: Connector, expected: Mapping[str, Collection[str]]) -> str | None:
    """Which expected list a source answers to: by kind (nextcloud, drive), or a folder by its name."""
    if connector.kind in expected:
        return connector.kind
    name = Path(str(getattr(connector, "label", ""))).name
    return name if name in expected else None


def preflight(
    connectors: Sequence[Connector],
    *,
    fetch_sample: bool = False,
    out: TextIO | None = None,
    expected: Mapping[str, Collection[str]] | None = None,
) -> int:
    """Print counts, skip reasons and warnings per source. Exit 1 when no source or any source fails, or,
    with `expected`, when a source does not list exactly its expected files (each difference is named)."""
    out = out or sys.stdout
    if not connectors:
        print("preflight: no source is configured", file=out)
        return 1
    failed = 0
    covered: set[str] = set()
    for connector in connectors:
        samples: list[tuple[Entry, bytes]] = []
        report = run_source(connector, fetch_limit=1 if fetch_sample else 0, on_document=_collect(samples))
        _print(connector, report, samples, out)
        bad = report.failed
        if expected is not None and not report.failed:
            key = expected_key(connector, expected)
            if key is None:
                print("  expected files: no list for this source", file=out)
                bad = True
            else:
                covered.add(key)
                bad = _compare(set(expected[key]), {Path(n).name for n in report.names}, key, out) or bad
        failed += bad
    if expected is not None:
        for key in sorted(set(expected) - covered):
            print(f"preflight: no source answers to the expected list '{key}'", file=out)
            failed += 1
    total = len(connectors)
    print(f"preflight: {max(total - failed, 0)} of {total} sources ok", file=out)
    return 1 if failed else 0


def _compare(want: set[str], got: set[str], key: str, out: TextIO) -> bool:
    for name in sorted(want - got):
        print(f"  missing: {name}", file=out)
    for name in sorted(got - want):
        print(f"  unexpected: {name}", file=out)
    if want == got:
        print(f"  expected files ({key}): all {len(want)} present, nothing else", file=out)
        return False
    return True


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
