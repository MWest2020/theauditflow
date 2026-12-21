from pathlib import Path

import pytest
import yaml

from theauditflow.config import REPO_ROOT
from theauditflow.packs.loader import PackError, load_pack

MANIFEST = [
    "5.2",
    "6.1.2",
    "6.1.3",
    "9.2",
    "9.3",
    "A.5.1",
    "A.5.15",
    "A.5.18",
    "A.5.24",
    "A.5.30",
    "A.6.3",
    "A.8.13",
    "A.8.15",
    "A.8.24",
    "A.8.28",
]
PACKS = REPO_ROOT / "normpacks"


def test_demo_pack_matches_manifest() -> None:
    pack = load_pack(PACKS)
    assert [r.clause for r in pack.requirements] == MANIFEST
    assert pack.subset_note == "15 of the standard's requirements; not a full assessment"


def _broken(tmp_path: Path, change) -> Path:  # type: ignore[no-untyped-def]
    raw = yaml.safe_load((PACKS / "iso27001-2022-demo" / "pack.yaml").read_text(encoding="utf-8"))
    change(raw)
    d = tmp_path / "iso27001-2022-demo"
    d.mkdir()
    (d / "pack.yaml").write_text(yaml.safe_dump(raw), encoding="utf-8")
    return tmp_path


def test_missing_flag_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError, match="documented_information_required"):
        load_pack(_broken(tmp_path, lambda r: r["requirements"][3].pop("documented_information_required")))


def test_field_for_standard_text_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError):
        load_pack(_broken(tmp_path, lambda r: r["requirements"][0].update(text="...")))


def test_long_question_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError):
        load_pack(_broken(tmp_path, lambda r: r["requirements"][0].update(question="x" * 301)))


def test_reviewer_is_required(tmp_path: Path) -> None:
    with pytest.raises(PackError):
        load_pack(_broken(tmp_path, lambda r: r.pop("reviewer")))
