"""The counting of the masking round trip (src/theauditflow/evaluation_roundtrip.py), without a model."""

from __future__ import annotations

from pathlib import Path

from theauditflow.config import REPO_ROOT
from theauditflow.evaluation_roundtrip import answer_forms, payload_leaks, plant_demo, residue
from theauditflow.masking.detector import StaticDetector
from theauditflow.masking.mask import Masker

TEXT_DIR = REPO_ROOT / "eval" / "demo" / "documents" / "text"


def test_plant_demo_is_deterministic_and_recorded(tmp_path: Path) -> None:
    a = plant_demo(TEXT_DIR, tmp_path / "a")
    b = plant_demo(TEXT_DIR, tmp_path / "b")
    assert a == b and {g.kind for g in a} == {"PERSON", "EMAIL", "PHONE", "IBAN"}
    texts = " ".join(" ".join(p.read_text(encoding="utf-8").split()) for p in (tmp_path / "a").iterdir())
    assert all(" ".join(g.value.split()) in texts for g in a)
    # the originals are untouched: only the copy carries the planted values
    assert not any(g.value in p.read_text(encoding="utf-8") for g in a for p in TEXT_DIR.iterdir())


def test_payload_leaks_counts_whole_values_and_name_parts() -> None:
    from theauditflow.evaluation_roundtrip import PlantedValue

    gold = [PlantedValue("d", "PERSON", "Anouk van Brinkman"), PlantedValue("d", "EMAIL", "a.b@example.nl")]
    got = payload_leaks(gold, ["Owner: [PERSON-0123456789], mail a.b@example.nl", "approved by Brinkman"])
    assert got["PERSON"] == {"values": 1, "whole": 0, "name_part": 1}
    assert got["EMAIL"]["whole"] == 1


def test_answer_forms_tell_intact_unbracketed_flagged_unflagged_and_dropped() -> None:
    m = Masker(b"k" * 32)
    req = m.mask("Owner Anouk Bakker, mail a.b@example.nl.", StaticDetector({"Anouk Bakker": "PERSON"}).detect(
        "Owner Anouk Bakker, mail a.b@example.nl."
    )).masked  # fmt: skip
    person, email = sorted(s for s in m.surface if s in req)[::-1]  # PERSON before EMAIL
    code = person[1:-1].split("-", 1)[1]
    assert +answer_forms(f"{person} owns it.", req, m) == {"intact": 1, "dropped": 1}
    assert answer_forms(f"[person-{code[:6]}] owns it.", req, m)["flagged"] == 1
    assert +answer_forms(f"PERSON-{code} owns it.", req, m) == {"unbracketed": 1, "dropped": 1}
    assert +answer_forms(f"PERSON-{code}] owns it.", req, m) == {"unbracketed": 1, "dropped": 1}
    assert answer_forms("PERSON-ABCDEFGH2K owns it.", req, m)["flagged"] == 1  # not this request's code
    assert answer_forms("PERSON-ABCDEFGHJK owns it.", req, m)["flagged"] == 0  # no digit: a hyphenated word
    assert answer_forms(f"[PERSOON-{code}] owns it.", req, m)["unflagged"] == 1
    assert residue([f"x {person} y", "[unknown reference]"], {code}) == {
        "placeholders": 1,
        "codes": 1,
        "unknown_references": 1,
    }
    assert email.startswith("[EMAIL-")


def test_unflagged_shapes_name_the_form_without_the_value() -> None:
    from theauditflow.evaluation_roundtrip import unflagged_shapes

    text = "Hi PERSON-ABCDEFGHJK, [PERSOON-ABCDEFGHJK], [ABCDEFGHJK] and ABCDEFGHJK."
    assert unflagged_shapes(text, {"ABCDEFGHJK"}) == {"PERSON-CODE": 1, "[PERSOON-CODE]": 1, "[CODE]": 1, "CODE": 1}
