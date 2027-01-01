from pathlib import Path

import pytest
import yaml

from theauditflow.config import REPO_ROOT
from theauditflow.packs.loader import PackError, load_pack, load_packs

DEMO_SCOPE_27001 = [
    "5.2",
    "6.1.2",
    "6.1.3",
    "9.2.2",
    "9.3.3",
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
DEMO_SCOPE_9001 = ["4.3", "5.2", "6.2", "7.2", "7.5.3", "8.2.1", "8.4.1", "8.7", "9.1.2", "9.2", "9.3", "10.2"]
PACKS = REPO_ROOT / "normpacks"


def test_full_packs_load() -> None:
    packs = load_packs(PACKS)
    assert (
        len(packs["iso27001-2022"].requirements) == 123
    )  # clauses 4 to 10 (30, with 9.2 and 9.3 split) and Annex A (93)
    assert len(packs["iso9001-2015"].requirements) == 53
    annex = [r.clause for r in packs["iso27001-2022"].requirements if r.clause.startswith("A.")]
    assert len(annex) == 93
    assert {c.split(".")[1] for c in annex} == {"5", "6", "7", "8"}


def test_demo_scope_is_in_the_packs_with_search_terms() -> None:
    packs = load_packs(PACKS)
    for pack_id, scope in (("iso27001-2022", DEMO_SCOPE_27001), ("iso9001-2015", DEMO_SCOPE_9001)):
        by_clause = packs[pack_id].by_clause()
        for clause in scope:
            assert clause in by_clause, (pack_id, clause)
            assert by_clause[clause].search_terms, (pack_id, clause)


def test_every_pack_names_a_reviewer_and_has_no_text_field() -> None:
    for pack in load_packs(PACKS).values():
        assert pack.reviewer.name
        assert "not included" in pack.licence


def _broken(tmp_path: Path, change) -> Path:  # type: ignore[no-untyped-def]
    raw = yaml.safe_load((PACKS / "iso27001-2022" / "pack.yaml").read_text(encoding="utf-8"))
    change(raw)
    d = tmp_path / "iso27001-2022"
    d.mkdir()
    (d / "pack.yaml").write_text(yaml.safe_dump(raw), encoding="utf-8")
    return tmp_path


def test_missing_flag_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError, match="documented_information_required"):
        load_pack(
            _broken(tmp_path, lambda r: r["requirements"][3].pop("documented_information_required")), "iso27001-2022"
        )


def test_field_for_standard_text_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError):
        load_pack(_broken(tmp_path, lambda r: r["requirements"][0].update(text="...")), "iso27001-2022")


def test_long_question_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError):
        load_pack(_broken(tmp_path, lambda r: r["requirements"][0].update(question="x" * 301)), "iso27001-2022")


def test_reviewer_is_required(tmp_path: Path) -> None:
    with pytest.raises(PackError):
        load_pack(_broken(tmp_path, lambda r: r.pop("reviewer")), "iso27001-2022")


def test_mismatched_id_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError, match="does not match"):
        load_pack(_broken(tmp_path, lambda r: r.update(id="other")), "iso27001-2022")


def test_normative_wording_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError, match="normative wording"):
        load_pack(
            _broken(tmp_path, lambda r: r["requirements"][0].update(question="The organisation shall do this?")),
            "iso27001-2022",
        )


def test_statement_instead_of_question_is_refused(tmp_path: Path) -> None:
    with pytest.raises(PackError, match="not phrased as a question"):
        load_pack(
            _broken(tmp_path, lambda r: r["requirements"][0].update(question="Policies exist and are approved.")),
            "iso27001-2022",
        )


def test_only_our_own_fields_reach_a_model() -> None:
    req = load_packs(PACKS)["iso27001-2022"].by_clause()["A.5.18"]
    assert set(req.for_model()) == {"clause", "label", "question", "documented_information_required"}


def test_a_sub_clause_relates_to_its_parent_in_the_shared_structure() -> None:
    from theauditflow.sample.overview import same_structure

    assert same_structure("9.2.2", "9.2") and same_structure("9.3", "9.3.1") and same_structure("5.2", "5.2")
    assert not same_structure("9.2.1", "9.2.2")
    assert not same_structure("A.5.1", "A.5.1")  # Annex A is not shared
    assert not same_structure("8.2", "8.2.1")  # past 8.1 each standard has its own clause 8
    assert same_structure("8.1", "8.1")


def test_27001_has_the_2022_sub_clauses_of_9_2_and_9_3() -> None:
    clauses = load_packs(PACKS)["iso27001-2022"].by_clause()
    assert {"9.2.1", "9.2.2", "9.3.1", "9.3.2", "9.3.3"} <= set(clauses)
    assert "9.2" not in clauses and "9.3" not in clauses
