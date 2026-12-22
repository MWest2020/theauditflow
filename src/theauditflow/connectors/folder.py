"""Local directory source, off by default (operator configuration only).

Used with the bundled synthetic set when Drive and Nextcloud are unreachable. Symbolic links that
resolve outside the root are refused and counted as `fetch_error`; directory links are never
followed, so nothing is read twice and nothing outside the root is reached.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from theauditflow.config import FolderSource
from theauditflow.connectors.base import CheckResult, Entry, FetchFailed, SkipReason, StopCode

MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".doc": "application/msword",
    ".xls": "application/vnd.ms-excel",
    ".odt": "application/vnd.oasis.opendocument.text",
    ".ods": "application/vnd.oasis.opendocument.spreadsheet",
    ".md": "text/markdown",
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
WRITABLE_WARNING = "this process could write to the folder; this connector cannot"


def media_type_for(name: str) -> str:
    return MEDIA_TYPES.get(Path(name).suffix.lower(), "application/octet-stream")


class FolderConnector:
    kind = "folder"

    def __init__(self, settings: FolderSource) -> None:
        self._settings = settings
        self._root = settings.path.resolve()
        self.label = str(settings.path)

    def _inside(self, path: Path) -> Path | None:
        resolved = path.resolve()
        return resolved if resolved.is_relative_to(self._root) else None

    def check(self) -> CheckResult:
        if not self._root.is_dir():
            return CheckResult(reachable=False, root_visible=False, can_write=False, error=StopCode.ROOT_NOT_VISIBLE)
        can_write = os.access(self._root, os.W_OK)
        return CheckResult(
            reachable=True, root_visible=True, can_write=can_write, warnings=(WRITABLE_WARNING,) if can_write else ()
        )

    def fetch(self, entry: Entry) -> bytes:
        if entry.skip is not None:
            raise FetchFailed(entry.skip, "entry was skipped when listed")
        target = self._inside(self._root / entry.path)
        if target is None:
            raise FetchFailed(SkipReason.FETCH_ERROR, "path resolves outside the root")
        cap = self._settings.max_file_bytes
        try:
            with target.open("rb") as fh:
                data = fh.read(cap + 1)
        except OSError as exc:
            raise FetchFailed(SkipReason.FETCH_ERROR, type(exc).__name__) from None
        if len(data) > cap:
            raise FetchFailed(SkipReason.TOO_LARGE, f"over {cap} bytes")
        return data

    def list(self) -> Iterator[Entry]:
        s = self._settings
        seen = 0
        for dirpath, dirnames, filenames in os.walk(self._root, followlinks=False):
            here = Path(dirpath)
            rel_dir = here.relative_to(self._root)
            depth = 0 if rel_dir == Path(".") else len(rel_dir.parts)
            dirnames.sort()
            keep: list[str] = []
            for d in dirnames:
                full = here / d
                rel = full.relative_to(self._root).as_posix()
                if full.is_symlink():
                    if self._inside(full) is None:
                        seen += 1
                        yield _skipped(rel, SkipReason.FETCH_ERROR, "inode/directory")
                    continue  # links inside the root are not followed: their files are listed once already
                if depth + 1 > s.max_depth:
                    seen += 1
                    yield _skipped(rel, SkipReason.TOO_LARGE, "inode/directory")
                    continue
                keep.append(d)
            dirnames[:] = keep
            for name in sorted(filenames):
                if seen >= s.max_entries:
                    yield _skipped(rel_dir.as_posix(), SkipReason.TOO_LARGE, "inode/directory", "(entry cap reached)")
                    return
                seen += 1
                full = here / name
                rel = full.relative_to(self._root).as_posix()
                target = self._inside(full)
                if target is None:
                    yield _skipped(rel, SkipReason.FETCH_ERROR, media_type_for(name))
                    continue
                if not target.is_file():
                    yield _skipped(rel, SkipReason.UNSUPPORTED_TYPE, "application/octet-stream")
                    continue
                st = target.stat()
                yield Entry(
                    native_id=rel,
                    path=rel,
                    name=name,
                    media_type=media_type_for(name),
                    size=st.st_size,
                    modified=datetime.fromtimestamp(st.st_mtime, tz=UTC),
                    revision=f"{st.st_mtime_ns}-{st.st_size}",
                    skip=SkipReason.TOO_LARGE if st.st_size > s.max_file_bytes else None,
                )


def _skipped(rel: str, reason: SkipReason, media_type: str, name: str | None = None) -> Entry:
    return Entry(native_id=rel, path=rel, name=name or rel.rsplit("/", 1)[-1], media_type=media_type, skip=reason)
