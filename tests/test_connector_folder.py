"""Local folder connector: reads only below its root."""

from __future__ import annotations

from pathlib import Path

import pytest

from theauditflow.config import FolderSource
from theauditflow.connectors.base import Entry, FetchFailed, SkipReason
from theauditflow.connectors.folder import FolderConnector
from theauditflow.connectors.inventory import run_source


@pytest.fixture
def tree(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "root"
    outside = tmp_path / "outside"
    (root / "Beleid").mkdir(parents=True)
    outside.mkdir()
    (root / "Beleid" / "beleid.md").write_text("# Beleid\n")
    (root / "plan.pdf").write_bytes(b"%PDF-1.7")
    (outside / "secret.txt").write_text("not yours")
    return root, outside


def test_lists_and_reads(tree: tuple[Path, Path]) -> None:
    root, _ = tree
    folder = FolderConnector(FolderSource(path=root))
    assert folder.check().ok
    entries = list(folder.list())
    assert [(e.path, e.media_type) for e in entries] == [
        ("plan.pdf", "application/pdf"),
        ("Beleid/beleid.md", "text/markdown"),
    ]
    assert entries[0].size == 8 and entries[0].modified is not None and entries[0].revision
    assert folder.fetch(entries[1]) == b"# Beleid\n"


def test_symlink_escaping_the_root_is_refused(tree: tuple[Path, Path]) -> None:
    root, outside = tree
    (root / "link.txt").symlink_to(outside / "secret.txt")
    (root / "linkdir").symlink_to(outside, target_is_directory=True)
    (root / "inside.md").symlink_to(root / "Beleid" / "beleid.md")
    folder = FolderConnector(FolderSource(path=root))
    report = run_source(folder, on_document=lambda e, b: None)
    skipped = {e.path: e.skip for e in folder.list() if e.skip}
    assert skipped == {"link.txt": SkipReason.FETCH_ERROR, "linkdir": SkipReason.FETCH_ERROR}
    assert report.skipped == {SkipReason.FETCH_ERROR: 2}
    assert report.read == 3  # plan.pdf, beleid.md and the link that stays inside
    for path in ("link.txt", "../outside/secret.txt", "linkdir/secret.txt"):
        with pytest.raises(FetchFailed):
            folder.fetch(Entry(native_id=path, path=path, name=path, media_type="text/plain"))


def test_size_and_depth_caps(tree: tuple[Path, Path]) -> None:
    root, _ = tree
    (root / "a" / "b").mkdir(parents=True)
    (root / "a" / "b" / "deep.txt").write_text("deep")
    report = run_source(FolderConnector(FolderSource(path=root, max_depth=1, max_file_bytes=5)))
    assert report.skipped == {SkipReason.TOO_LARGE: 3}  # plan.pdf (8 bytes), beleid.md (9 bytes), folder a/b


def test_missing_root_is_not_visible(tmp_path: Path) -> None:
    result = FolderConnector(FolderSource(path=tmp_path / "nope")).check()
    assert not result.ok and result.error is not None
