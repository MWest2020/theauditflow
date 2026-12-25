"""The notebooks' code (notebooks/lab.py): company plans, the writer's checks, a scan through the API, compare.

The real writer and scanner call a model; here a fake writer and the fake provider run the same path.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import nbformat
import pytest

from tests.conftest import PASSWORD, WsClient
from theauditflow.api import auth
from theauditflow.api.app import create_app
from theauditflow.config import REPO_ROOT, Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.llm.select import provider_from_settings
from theauditflow.packs.importer import import_standard
from theauditflow.packs.loader import load_packs
from theauditflow.worker.main import drain

sys.path.insert(0, str(REPO_ROOT / "notebooks"))
import lab

COMPANIES = ("saas-40", "municipality", "manufacturer")


def fake_writer(system: str, user: str, schema: dict[str, Any]) -> dict[str, Any]:
    """States every fact verbatim under a heading, and quotes each fact's first sentence."""
    assert "Do not copy text from any real standard" in system
    facts = re.findall(r"^- ([0-9.]+#\d+|X\d[ab]): (.+)$", user, re.MULTILINE)
    title = re.search(r"^Document to write: (.+)$", user, re.MULTILINE)
    assert title is not None
    body = "\n\n".join(text for _, text in facts) or "This document describes the organisation."
    text = f"# {title[1]}\n\nOwner: the fictional organisation. Version 1.0.\n\n{body}\n" + "\nContext. " * 20
    return {"text": text, "quotes": [{"fact": fid, "quote": t.split(". ")[0][:200]} for fid, t in facts]}


def test_every_plan_covers_the_whole_standard_with_every_state() -> None:
    norm = import_standard(lab.NORM.name, "text/markdown", lab.NORM.read_bytes())
    clauses = {r.clause for r in norm.requirements if r.included}
    assert set(lab.subjects()) == clauses
    for company in COMPANIES:
        spec = lab.load_spec(company)
        assert set(spec["plan"]) == clauses, company
        states = {p["state"] for p in spec["plan"].values()}
        assert states == set(lab.STATES), company
        for clause, p in spec["plan"].items():
            assert p["state"] in p["accepted"], (company, clause)
            docs = {f["doc"] for f in p.get("facts") or []}
            assert docs <= set(spec["documents"]), (company, clause)
            if p["state"] == "unclear_interview":
                assert not docs, (company, clause)  # nothing may be written about it
            elif p["state"] == "conform":
                assert docs, (company, clause)  # a conform answer needs evidence
        for cid, c in (spec.get("contradictions") or {}).items():
            assert c["a"]["doc"] != c["b"]["doc"] and set(c["requirements"]) <= clauses, (company, cid)
    names = {lab.load_spec(c)["name"] for c in COMPANIES}
    assert len(names) == 3


def test_the_writer_prompt_is_versioned_and_says_what_it_must() -> None:
    version, digest = lab.prompt_version()
    assert re.fullmatch(r"writer-\d+", version) and len(digest) == 16
    system = lab.system_prompt()
    for rule in ("State every fact", "Add nothing about the subjects", "literal, contiguous copy", "fictional"):
        assert rule in system


def test_a_brief_carries_the_facts_of_its_document_and_the_silent_subjects() -> None:
    spec = lab.load_spec("saas-40")
    b = lab.brief(spec, "A8")
    assert "- 6.2#0: Every new employee completes" in b and "- X1b: IT removes a leaver's access" in b
    assert "screening of new staff" in b  # 6.1 is left open: no document may mention it
    assert "8.1#0" not in b  # another document's fact


def test_quotes_must_occur_literally() -> None:
    text = "# Policy\n\nThe policy is **approved** by the board.\nIt is reviewed\nevery year."
    good, problems = lab.check_quotes(
        text,
        [
            {"fact": "4.1#0", "quote": "The policy is approved by the board."},
            {"fact": "X1a", "quote": "It is reviewed yearly."},
        ],
        ["4.1#0", "X1a", "4.2#0"],
    )
    assert set(good) == {"4.1#0"}
    assert problems == ["X1a: quote not found literally in the text", "4.2#0: no quote"]


def test_a_writer_that_misquotes_is_asked_again_then_refused(tmp_path: Path) -> None:
    calls: list[str] = []

    def bad(system: str, user: str, schema: dict[str, Any]) -> dict[str, Any]:
        calls.append(user)
        out = fake_writer(system, user, schema)
        out["quotes"] = [
            {"fact": q["fact"], "quote": "Words that are nowhere in the text at all."} for q in out["quotes"]
        ]
        return out

    with pytest.raises(RuntimeError, match="quotes still wrong"):
        lab.write_company("saas-40", bad, tmp_path, tries=2)
    assert len(calls) == 2 and "Your previous answer had these problems" in calls[1]


@pytest.fixture
def lab_client(make_settings: Callable[..., Settings], tmp_path: Path) -> tuple[WsClient, Settings, Path]:
    company = lab.write_company("saas-40", fake_writer, tmp_path / "generated")
    settings = make_settings(
        data_mode="scan", folder_source_enabled=True, folder_source_path=str(company / "documents" / "drive")
    )
    auth.throttle.reset()
    c = WsClient(create_app(settings), base_url="https://testserver")
    assert c.post("/v1/session", json={"password": PASSWORD}).status_code == 200
    return c, settings, company


def test_write_then_scan_twice_through_the_api_then_compare(
    lab_client: tuple[WsClient, Settings, Path], db: Database
) -> None:
    c, settings, company = lab_client
    gold = (company / "gold.yaml").read_text(encoding="utf-8")
    assert "must_not_be_conform" in gold and len(list((company / "documents" / "drive").iterdir())) == 8
    log = json.loads((company / "writer-log.json").read_text(encoding="utf-8"))
    assert log["prompt"] == lab.prompt_version()[0] and set(log["documents"]) == {f"A{i}" for i in range(1, 9)}

    def work() -> None:
        sources = configured_sources(settings)
        drain(db, settings, provider_from_settings(settings), load_packs(settings.normpack_dir), sources, "lab")

    runs = [lab.scan_run(c, f"saas-40 run {n}", wait=work) for n in (1, 2)]
    assert runs[0]["workspace"] != runs[1]["workspace"]  # fresh workspace, no shared cache
    assert all(r["status"]["state"] in ("succeeded", "partial") for r in runs)
    keys = {r["key"] for r in runs[0]["overview"]["triage"]["requirements"]}
    assert len(keys) == 24 and all(k.startswith(runs[0]["standard"] + ":") for k in keys)
    lab.save_run("saas-40", 1, runs[0], company / "runs")
    out = lab.compare(company, runs, provider="fake")
    assert out["requirements"] == 24 and out["runs_agree"] == 24  # the fake provider answers the same twice
    assert out["contradictions_planted"] == 2
    assert "| Requirement | Gold | Accepted | Run 1 | Run 2 |" in out["report"]


def test_the_notebooks_are_valid_and_only_call_the_lab_module() -> None:
    books = sorted((REPO_ROOT / "notebooks").glob("*.ipynb"))
    assert [b.name for b in books] == [
        "01-generate.ipynb",
        "02-scan-via-api.ipynb",
        "03-compare.ipynb",
        "04-variance.ipynb",
    ]
    for b in books:
        nb = nbformat.read(b, as_version=4)
        nbformat.validate(nb)
        code = "\n".join(c.source for c in nb.cells if c.cell_type == "code")
        assert "import lab" in code, b.name
        assert not re.search(r"\b(requests|urllib|subprocess)\b", code), b.name  # the API only, through lab
        assert all(not c.get("outputs") for c in nb.cells if c.cell_type == "code"), f"{b.name}: clear outputs"


def _dump(states: dict[str, str], pairs: list[list[str]], asked: list[str]) -> dict[str, Any]:
    return {
        "tokens_in": 10,
        "tokens_out": 5,
        "requirements": {k: {"state": s, "basis": "quote", "documents": ["W1"]} for k, s in states.items()},
        "contradictions": [{"documents": p, "topic": "x"} for p in pairs],
        "claims": [{"document": "W1", "topic": "other", "quote": "Back-ups 14 dagen."}],
        "asked": asked,
    }


def test_variance_counts_agreement_flips_and_runs_that_pass_alone() -> None:
    expected = {
        "contradictions": {"X1": {"documents": ["W1", "W2"], "requirements": ["p:1"]}},
        "requirements": {
            "p": {
                "1": {"accepted": ["minor", "major"], "evidence": ["W1"]},
                "2": {"accepted": ["unclear_interview"], "evidence": []},
            }
        },
        "must_not_be_conform": {"p": ["1", "2"]},
        "thresholds": {"within_accepted": 1.0},
    }
    good = _dump({"p:1": "minor", "p:2": "unclear_interview"}, [["W1", "W2"]], ["p:2"])
    flip = _dump({"p:1": "major", "p:2": "unclear_interview"}, [], ["p:2"])
    v = lab.variance([good, good, flip], expected)
    p = v["packs"]["p"]
    assert (p["unanimous"], p["runs_passed"]) == (1, 2)
    assert v["contradictions"] == {"X1": 2} and v["unexpected_per_run"] == [0, 0, 0]
    r1 = next(r for r in v["requirements"] if r["key"] == "p:1")
    assert (r1["modal"], r1["flips"], r1["within"]) == ("minor", 1, 3)
    assert abs(p["pairwise_agreement"] - (1 + 0.5 + 0.5) / 3) < 1e-9
    assert "| p:1 | minor |" in lab.variance_report("set", v)


def test_a_planted_lapse_counts_as_found_when_triage_says_minor_quoting_both_documents() -> None:
    # ADR 0013: a rule in one document and a record in another that it is not followed is a minor
    # nonconformity, not a contradiction; the planted lapse is found through triage.
    expected = {
        "contradictions": {"X1": {"kind": "lapse", "documents": ["W1", "W2"], "requirements": ["p:1"]}},
        "requirements": {"p": {"1": {"accepted": ["minor", "major"], "evidence": []}}},
        "must_not_be_conform": {"p": ["1"]},
        "thresholds": {},
    }

    def run(state: str, docs: list[str]) -> dict[str, Any]:
        d = _dump({"p:1": state}, [], [])
        d["requirements"]["p:1"]["documents"] = docs
        return d

    v = lab.variance(
        [run("minor", ["W1", "W2"]), run("minor", ["W1"]), run("major", ["W1", "W2"]), run("minor", ["W1", "W2"])],
        expected,
    )
    assert v["contradictions"] == {"X1": 2}
    assert v["packs"]["p"]["runs_passed"] == 2
    plain = {"X1": {k: w for k, w in expected["contradictions"]["X1"].items() if k != "kind"}}
    assert lab.variance([run("minor", ["W1", "W2"])] * 2, {**expected, "contradictions": plain})["contradictions"] == {
        "X1": 0
    }
