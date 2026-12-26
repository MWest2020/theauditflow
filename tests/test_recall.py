"""Passage recall (openspec/changes/add-passage-recall): gold passages by code, step 1 without a model,
deterministic haystacks, recall from stored passage keys."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from theauditflow import evaluation_recall as rc
from theauditflow.analysis import pipeline as pl


def test_gold_passages_for_every_lab_company() -> None:
    for c in rc.COMPANIES:
        rs = rc.lab_set(c)
        assert rs.level == "passage" and len(rs.items) == 24
        with_gold = [k for k, v in rs.gold.items() if v]
        assert len(with_gold) >= 15
        keys = {pl.passage_key(p) for d in rs.docs for p in d.passages}
        assert all(f <= keys for v in rs.gold.values() for f in v)


def test_a_quote_found_nowhere_stops_the_builder(tmp_path: Path) -> None:
    root = tmp_path / "lab"
    src = rc.LAB
    (root / "companies").mkdir(parents=True)
    (root / "companies" / "saas-40.yaml").write_text((src / "companies" / "saas-40.yaml").read_text())
    gold = yaml.safe_load((src / "generated" / "saas-40" / "gold.yaml").read_text())
    gold["gold"]["4.1"]["quotes"][0]["text"] = "A sentence that no document of this company contains at all."
    (root / "generated" / "saas-40").mkdir(parents=True)
    (root / "generated" / "saas-40" / "gold.yaml").write_text(yaml.safe_dump(gold))
    (root / "generated" / "saas-40" / "documents").symlink_to(src / "generated" / "saas-40" / "documents")
    with pytest.raises(rc.GoldError, match=r"saas-40: requirement 4.1, fact 1"):
        rc.lab_set("saas-40", root)


def test_below_the_cap_every_passage_goes_on() -> None:
    rs = rc.lab_set("saas-40")
    s = rc.summarise(rc.step1(rs))
    assert s["cut"] is False and s["all"]["recall"] == 1.0


def test_framework_sets_are_measured_at_document_level() -> None:
    rs = rc.framework_set("soc2")
    assert rs.level == "document" and rs.items
    assert rc.summarise(rc.step1(rs))["all"]["recall"] == 1.0


def test_haystack_is_deterministic_for_a_seed_and_cuts() -> None:
    base = rc.lab_set("saas-40")
    a = rc.haystack(base, 250, "off_topic", seed=7)
    b = rc.haystack(base, 250, "off_topic", seed=7)
    assert [d.id for d in a.docs] == [d.id for d in b.docs] and len(a.docs) == 250
    assert [d.passages for d in a.docs] == [d.passages for d in b.docs]
    assert [d.id for d in rc.haystack(base, 250, "off_topic", seed=8).docs] != [d.id for d in a.docs]
    assert base.originals <= {d.id for d in a.docs}
    assert rc.summarise(rc.step1(a))["cut"] is True


def test_recall_from_stored_keys() -> None:
    rs = rc.lab_set("saas-40")
    key = next(k for k, v in rs.gold.items() if v)
    gold = sorted(rs.gold[key][0])[0]
    traces = {
        key: {
            "candidates": [gold, "x" * 20],
            "selected": ["x" * 20],
            "parts": [
                {"keys": [gold, "x" * 20], "picks": ["x" * 20], "failed": False},
                {"keys": ["y" * 20], "picks": ["y" * 20], "failed": True},
            ],
        }
    }
    out = rc.from_trace(rs, traces)
    assert out["after_candidates"] == 1 and out["after_selection"] == 0
    assert out["rank_in_part"] == {"not picked": 1} and out["part_failures"] == 1


def test_bm25_prefilter_runs_only_above_the_cap_and_weights_rare_words() -> None:
    from theauditflow.analysis.prefilter import Bm25Index

    rs = rc.lab_set("saas-40")
    index = Bm25Index.build(rs.docs)
    item = rs.items[0]
    every = [p for d in rs.docs for p in d.passages]
    picked, total = pl.candidates(item, rs.docs, 500, index)
    assert picked == every and total == len(every)  # below the cap: every passage, no pre-filter
    top, _ = pl.candidates(item, rs.docs, 5, index)
    assert len(top) == 5
    h = rc.haystack(rs, 1000, "off_topic", seed=1)
    count = rc.summarise(rc.step1(h))["all"]["found"]
    bm25 = rc.summarise(rc.step1(h, method="bm25"))["all"]["found"]
    assert bm25 > count
