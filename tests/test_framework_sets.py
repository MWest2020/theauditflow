"""Framework sets (`eval/frameworks/<set>/`): the gold answers agree with the packs, the documents and
the expected states, and every gold quote is in its document word for word."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from theauditflow.analysis.quotes import verify_quote
from theauditflow.config import REPO_ROOT, Settings
from theauditflow.framework_eval import DEFAULT_THRESHOLDS
from theauditflow.packs.loader import load_packs

SETS = sorted(p.parent for p in (REPO_ROOT / "eval" / "frameworks").glob("*/expected.yaml"))
STATES = {"conform", "minor", "major", "unclear_interview"}


def _load(d: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    gold = yaml.safe_load((d / "sample.yaml").read_text(encoding="utf-8"))
    expected = yaml.safe_load((d / "expected.yaml").read_text(encoding="utf-8"))
    return gold, expected


def test_there_are_framework_sets() -> None:
    assert len(SETS) >= 3


@pytest.mark.parametrize("d", SETS, ids=lambda p: p.name)
def test_set_is_consistent(d: Path) -> None:
    gold, expected = _load(d)
    assert expected["kind"] == "framework"
    packs = load_packs(REPO_ROOT / "normpacks")
    files = expected["files"]
    texts = {gid: (d / "documents" / "files" / rel).read_text(encoding="utf-8") for gid, rel in files.items()}
    doc_ids = {doc["id"] for doc in gold["documents"]}
    assert doc_ids == set(files), "sample.yaml documents and expected.yaml files differ"
    for doc in gold["documents"]:
        assert files[doc["id"]] == f"{doc['source']}/{doc['name']}"

    def quote_ok(q: dict[str, str]) -> None:
        assert q["doc"] in texts, q
        assert verify_quote(texts[q["doc"]], q["text"]), f"{q['doc']}: {q['text']!r} is not in the document"

    scope = {std["pack"]: std["requirements"] for std in gold["standards"]}
    assert set(scope) == set(expected["requirements"])
    for pack, reqs in scope.items():
        assert pack in packs, f"no norm pack {pack}"
        clauses = packs[pack].by_clause()
        assert set(reqs) == set(expected["requirements"][pack]), pack
        for clause, a in reqs.items():
            assert clause in clauses, f"{pack} has no clause {clause}"
            want = expected["requirements"][pack][clause]
            assert a["state"] in STATES and a["state"] == want["accepted"][0], (pack, clause)
            assert set(want["accepted"]) <= STATES
            assert set(want.get("evidence", [])) <= set(files)
            for q in a.get("quotes", []):
                quote_ok(q)
            if a["state"] != "conform":
                assert a.get("action") or a.get("questions"), (pack, clause)
        for clause in (expected.get("must_not_be_conform") or {}).get(pack, []):
            assert clause in reqs and "conform" not in expected["requirements"][pack][clause]["accepted"]
    for t in gold.get("landscape") or []:
        for st in t["statements"]:
            for q in st["quotes"]:
                quote_ok(q)
    by_id = {c["id"]: c for c in gold.get("contradictions") or []}
    assert set(by_id) == set(expected.get("contradictions") or {})
    for cid, want in (expected.get("contradictions") or {}).items():
        c = by_id[cid]
        quote_ok(c["a"])
        quote_ok(c["b"])
        assert {c["a"]["doc"], c["b"]["doc"]} == set(want["documents"])
    for k, v in (expected.get("thresholds") or {}).items():  # a set may be stricter, never looser
        default = DEFAULT_THRESHOLDS[k]
        assert (v <= default) if k.startswith("max_") else (v >= default), k


@pytest.mark.parametrize("d", SETS, ids=lambda p: p.name)
def test_gold_answers_pass_the_framework_evaluation(
    d: Path, make_settings: Callable[..., Settings], tmp_path: Path
) -> None:
    """The whole evaluation path with the fake provider, which replays the set's gold answers: every pack
    passes, and the report names each pack. Proves the harness and the set, not a model."""
    from theauditflow.evaluation import main as evaluate

    folders = sorted({rel.split("/", 1)[0] for rel in _load(d)[1]["files"].values()})
    # A set with a large scope names the token budget per scan its runs need (TOKEN_BUDGET for a real run).
    budget = _load(d)[1].get("token_budget")
    settings = make_settings(
        data_mode="scan",
        sample_dir=d,
        folder_source_enabled=True,
        folder_source_path=",".join(str(d / "documents" / "files" / f) for f in folders),
        **({"token_budget": int(budget)} if budget else {}),
    )
    out = tmp_path / "report.md"
    assert evaluate(settings, 1, out) == 0
    text = out.read_text(encoding="utf-8")
    for pack in _load(d)[1]["requirements"]:
        assert f"| `{pack}` | **passed**" in text


def test_a_conform_on_a_must_not_be_conform_requirement_fails_the_pack(
    make_settings: Callable[..., Settings], tmp_path: Path
) -> None:
    """The gold answers of one requirement say conform; the expected file now forbids it: that pack fails."""
    import shutil

    from theauditflow.evaluation import main as evaluate

    src = next(d for d in SETS if d.name == "soc2")
    d = tmp_path / "soc2"
    shutil.copytree(src, d)
    _, expected = _load(d)
    pack = next(iter(expected["requirements"]))
    clause = next(c for c, r in expected["requirements"][pack].items() if r["accepted"] == ["conform"])
    expected["requirements"][pack][clause]["accepted"] = ["minor"]
    expected.setdefault("must_not_be_conform", {}).setdefault(pack, []).append(clause)
    (d / "expected.yaml").write_text(yaml.safe_dump(expected, allow_unicode=True), encoding="utf-8")
    folders = sorted({rel.split("/", 1)[0] for rel in expected["files"].values()})
    settings = make_settings(
        data_mode="scan",
        sample_dir=d,
        folder_source_enabled=True,
        folder_source_path=",".join(str(d / "documents" / "files" / f) for f in folders),
    )
    out = tmp_path / "report.md"
    assert evaluate(settings, 1, out) == 1
    assert f"| `{pack}` | **not passed**" in out.read_text(encoding="utf-8")


def test_a_lapse_is_found_only_as_a_minor_quoting_both_documents() -> None:
    from theauditflow.framework_eval import lapse_hit

    want = {"kind": "lapse", "documents": ["C2", "C7"], "requirements": ["own:7.4"]}
    assert lapse_hit(want, {"own:7.4": ("minor", {"C2", "C7", "C1"})}) == "minor own:7.4"
    assert lapse_hit(want, {"own:7.4": ("minor", {"C2"})}) is None
    assert lapse_hit(want, {"own:7.4": ("major", {"C2", "C7"})}) is None
    assert lapse_hit({**want, "kind": None}, {"own:7.4": ("minor", {"C2", "C7"})}) is None
