"""The sample screen matches the planted answers of the demo-evaluation spec."""

from typing import Any

from fastapi.testclient import TestClient

from theauditflow.analysis.quotes import normalise

ACCEPTED = {
    "5.2": {"conform"},
    "6.1.2": {"minor", "unclear_interview"},
    "6.1.3": {"minor", "major"},
    "9.2": {"minor", "major"},
    "9.3": {"conform", "minor"},
    "A.5.1": {"conform"},
    "A.5.15": {"conform", "minor"},
    "A.5.18": {"minor", "unclear_interview"},
    "A.5.24": {"conform", "minor"},
    "A.5.30": {"unclear_interview"},
    "A.6.3": {"conform"},
    "A.8.13": {"conform", "minor"},
    "A.8.15": {"unclear_interview"},
    "A.8.24": {"unclear_interview"},
    "A.8.28": {"unclear_interview"},
}
MUST_NOT_BE_CONFORM = {"6.1.2", "6.1.3", "9.2", "A.5.30", "A.8.15", "A.8.24", "A.8.28"}


def overview(c: TestClient) -> dict[str, Any]:
    r = c.get("/v1/overview")
    assert r.status_code == 200
    data: dict[str, Any] = r.json()
    return data


def test_marked_as_sample(signed_in: TestClient) -> None:
    o = overview(signed_in)
    assert o["data_origin"] == "sample"
    assert "fictional" in o["data_notice"]
    assert o["scan"]["llm_calls"] == 0


def test_counts_per_source(signed_in: TestClient) -> None:
    src = {s["id"]: s for s in overview(signed_in)["sources"]}
    assert (src["drive"]["seen"], src["drive"]["read"], src["drive"]["skipped"]) == (4, 3, 1)
    assert (src["nextcloud"]["seen"], src["nextcloud"]["read"], src["nextcloud"]["skipped"]) == (8, 6, 2)
    assert {r["reason"] for r in src["nextcloud"]["skipped_by_reason"]} == {"no_text_layer", "unsupported_type"}
    assert all(not s["can_write"] for s in src.values())


def test_groups_and_contradictions(signed_in: TestClient) -> None:
    o = overview(signed_in)
    groups = {g["id"]: g for g in o["duplicate_groups"]}
    assert set(groups["G1"]["document_ids"]) == {"D4", "N2"}
    assert groups["G2"]["primary_document_id"] == "D1"
    pairs = {(c["a"]["document_id"], c["b"]["document_id"]) for c in o["contradictions"]}
    assert pairs == {("D1", "N1"), ("D1", "N2"), ("D3", "N3")}


def test_states_within_accepted(signed_in: TestClient) -> None:
    reqs = {r["clause"]: r for r in overview(signed_in)["triage"]["requirements"]}
    assert len(reqs) == 15
    for clause, accepted in ACCEPTED.items():
        assert reqs[clause]["effective_state"] in accepted, clause
    assert all(reqs[c]["effective_state"] != "conform" for c in MUST_NOT_BE_CONFORM)
    for r in reqs.values():
        if r["effective_state"] == "conform":
            assert r["quotes"], r["clause"]
            assert any(q["document_id"] != "N7" for q in r["quotes"])


def test_landscape(signed_in: TestClient) -> None:
    land = overview(signed_in)["landscape"]
    topics = {t["key"] for t in land["topics"]}
    assert {"access_review", "backup_retention", "incident_reporting", "password_rules", "security_awareness"} <= topics
    assert {t["key"] for t in land["silent_topics"]} >= {"cryptography", "logging", "continuity", "secure_development"}
    assert all(t["statements"] and all(st["quotes"] for st in t["statements"]) for t in land["topics"])


def test_preparation(signed_in: TestClient) -> None:
    o = overview(signed_in)
    actions = o["preparation"]["actions"]
    kinds = {(a["source_type"], a["source_key"]): a["type"] for a in actions}
    for c in ("C1", "C2", "C3"):
        assert kinds[("contradiction", c)] == "resolve_contradiction"
    assert kinds[("document", "N6")] == "read_by_hand"
    for r in o["triage"]["requirements"]:
        if r["effective_state"] != "conform":
            assert ("requirement", r["clause"]) in kinds, r["clause"]
    asked = {q["clause"] for g in o["preparation"]["questions_by_role"] for q in g["questions"]}
    assert {"A.5.30", "A.8.15", "A.8.24", "A.8.28"} <= asked
    order = {"high": 0, "medium": 1, "low": 2, "none": 3}
    prios = [order[a["priority"]] for a in actions]
    assert prios == sorted(prios)
    assert o["preparation"]["readiness"]["summary"] == "0 of 15 decided"


def test_every_quote_is_literal(signed_in: TestClient) -> None:
    from theauditflow.config import REPO_ROOT

    o = overview(signed_in)
    files = {
        d["id"]: d
        for d in __import__("yaml").safe_load((REPO_ROOT / "eval/demo/sample.yaml").read_text(encoding="utf-8"))[
            "documents"
        ]
    }
    quotes = [q for t in o["landscape"]["topics"] for st in t["statements"] for q in st["quotes"]]
    quotes += [q for r in o["triage"]["requirements"] for q in r["quotes"]]
    quotes += [q for c in o["contradictions"] for q in (c["a"], c["b"])]
    assert len(quotes) > 30
    for q in quotes:
        text = (REPO_ROOT / "eval/demo/documents/text" / files[q["document_id"]]["text"]).read_text(encoding="utf-8")
        assert q["text"] in text
        assert normalise(q["text"]).text in normalise(text).text


def test_sample_quote_missing_refuses_start(tmp_path, make_settings) -> None:  # type: ignore[no-untyped-def]
    import shutil

    import pytest

    from theauditflow.api.app import create_app
    from theauditflow.config import REPO_ROOT
    from theauditflow.sample.overview import SampleError

    shutil.copytree(REPO_ROOT / "eval/demo", tmp_path / "demo")
    f = tmp_path / "demo/sample.yaml"
    f.write_text(
        f.read_text(encoding="utf-8").replace("Back-ups worden 30 dagen bewaard.", "Back-ups worden 90 dagen bewaard."),
        encoding="utf-8",
    )
    with pytest.raises(SampleError):
        create_app(make_settings(sample_dir=tmp_path / "demo"))
