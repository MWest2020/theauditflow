"""The masking evaluation's planter and leak counter on a small synthetic fixture (add-pseudonymisation 1.5)."""

from __future__ import annotations

from theauditflow import evaluation_masking as em
from theauditflow.masking.detector import Found
from theauditflow.masking.mask import Masker


def small() -> em.Planted:
    return em.plant(seed=3, per_type=12, persons=30)


def test_planter_is_checked_and_deterministic() -> None:
    p = small()
    assert em.check(p) == []
    assert sum(1 for g in p.gold if g.kind == "PERSON") == 30
    assert all(sum(1 for g in p.gold if g.kind == k) == 12 for k in em.TYPES if k != "PERSON")
    q = small()
    assert p.texts == q.texts and p.gold == q.gold


def test_leak_counter_sees_every_leak_without_masking_and_none_with_a_perfect_recogniser() -> None:
    p = small()
    m = Masker(b"k" * 32)
    # baseline (task 1.4): with no recogniser every name the patterns do not catch (initials with a
    # surname) leaks, so the harness can see them
    base = em.measure(p, m, lambda t: [])
    s = em.summary(base, em.COMPANIES)
    initials = sum(1 for g in p.gold if g.kind == "PERSON" and em.pattern_find(p.texts[g.unit][g.start : g.end]))
    assert s["PERSON"]["leaks"] == 30 - initials and s["PERSON"]["leaks"] > 10
    assert all(s[k]["leaks"] == 0 for k in em.TYPES if k not in ("PERSON",))
    names = {p.texts[g.unit][g.start : g.end]: g.unit for g in p.gold if g.kind == "PERSON"}

    def perfect(text: str) -> list[Found]:
        out = []
        for n in names:
            at = text.find(n)
            while at >= 0:
                out.append(Found("PERSON", at, at + len(n)))
                at = text.find(n, at + len(n))
        return out

    full = em.summary(em.measure(p, m, perfect), em.COMPANIES)
    assert all(full[k]["leaks"] == 0 for k in em.TYPES)
    assert "Anouk" not in repr(full)  # counts only


def test_payload_leaks_and_wilson_bound() -> None:
    assert em.payload_leaks(["Jan de\nVries", "x@y.nl"], ["... jan de vries ...", "nothing"]) == 1
    assert round(em.wilson_upper(0, 300), 4) == 0.0126
    assert em.wilson_upper(0, 0) == 1.0
