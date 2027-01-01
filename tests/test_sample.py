"""The sample screen matches the planted answers of the demo-evaluation spec."""

from typing import Any

from fastapi.testclient import TestClient

from theauditflow.analysis.quotes import normalise

ACCEPTED_27001 = {
    "5.2": {"conform"},
    "6.1.2": {"minor", "unclear_interview"},
    "6.1.3": {"minor", "major"},
    "9.2.2": {"minor", "major"},
    "9.3.3": {"conform", "minor"},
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
ACCEPTED_9001 = {
    "4.3": {"conform"},
    "5.2": {"conform"},
    "6.2": {"conform"},
    "7.2": {"minor"},
    "7.5.3": {"minor"},
    "8.2.1": {"conform", "minor"},
    "8.4.1": {"minor", "unclear_interview"},
    "8.7": {"unclear_interview"},
    "9.1.2": {"conform"},
    "9.2": {"minor", "major"},
    "9.3": {"minor"},
    "10.2": {"conform"},
}
ACCEPTED = {f"iso27001-2022:{k}": v for k, v in ACCEPTED_27001.items()} | {
    f"iso9001-2015:{k}": v for k, v in ACCEPTED_9001.items()
}
MUST_NOT_BE_CONFORM = {
    f"iso27001-2022:{c}" for c in ("6.1.2", "6.1.3", "9.2.2", "A.5.30", "A.8.15", "A.8.24", "A.8.28")
} | {f"iso9001-2015:{c}" for c in ("7.2", "7.5.3", "8.7", "9.2", "9.3")}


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
    assert (src["drive"]["seen"], src["drive"]["read"], src["drive"]["skipped"]) == (7, 6, 1)
    assert (src["nextcloud"]["seen"], src["nextcloud"]["read"], src["nextcloud"]["skipped"]) == (11, 9, 2)
    assert {r["reason"] for r in src["nextcloud"]["skipped_by_reason"]} == {"no_text_layer", "unsupported_type"}
    assert all(not s["can_write"] for s in src.values())


def test_groups_and_contradictions(signed_in: TestClient) -> None:
    o = overview(signed_in)
    groups = {g["id"]: g for g in o["duplicate_groups"]}
    assert set(groups["G1"]["document_ids"]) == {"D4", "N2"}
    assert groups["G2"]["primary_document_id"] == "D1"
    pairs = {(c["a"]["document_id"], c["b"]["document_id"]) for c in o["contradictions"]}
    assert pairs == {("D1", "N1"), ("D1", "N2"), ("D3", "N3"), ("D5", "N10"), ("D5", "N11")}
    assert ("D1", "N4") not in pairs and ("N4", "D1") not in pairs


def test_states_within_accepted(signed_in: TestClient) -> None:
    reqs = {r["key"]: r for r in overview(signed_in)["triage"]["requirements"]}
    assert len(reqs) == 27
    assert set(reqs) == set(ACCEPTED)
    for clause, accepted in ACCEPTED.items():
        assert reqs[clause]["effective_state"] in accepted, clause
    assert all(reqs[c]["effective_state"] != "conform" for c in MUST_NOT_BE_CONFORM)
    for r in reqs.values():
        if r["effective_state"] == "conform":
            assert r["quotes"], r["key"]
            assert any(q["document_id"] != "N7" for q in r["quotes"])


def test_landscape(signed_in: TestClient) -> None:
    land = overview(signed_in)["landscape"]
    topics = {t["key"] for t in land["topics"]}
    assert {"access_review", "backup_retention", "incident_reporting", "password_rules", "security_awareness"} <= topics
    assert {"complaint_handling", "quality_objectives", "competence", "customer_satisfaction"} <= topics
    silent = {t["key"] for t in land["silent_topics"]}
    assert silent >= {"cryptography", "logging", "continuity", "secure_development", "nonconforming_output"}
    assert all(t["statements"] and all(st["quotes"] for st in t["statements"]) for t in land["topics"])


def test_preparation(signed_in: TestClient) -> None:
    o = overview(signed_in)
    actions = o["preparation"]["actions"]
    kinds = {(a["source_type"], a["source_key"]): a["type"] for a in actions}
    for c in ("C1", "C2", "C3", "C4", "C5"):
        assert kinds[("contradiction", c)] == "resolve_contradiction"
    assert kinds[("document", "N6")] == "read_by_hand"
    for r in o["triage"]["requirements"]:
        if r["effective_state"] != "conform":
            assert ("requirement", r["key"]) in kinds, r["key"]
    asked = {q["requirement_key"] for g in o["preparation"]["questions_by_role"] for q in g["questions"]}
    assert {f"iso27001-2022:{c}" for c in ("A.5.30", "A.8.15", "A.8.24", "A.8.28")} <= asked
    assert "iso9001-2015:8.7" in asked
    order = {"high": 0, "medium": 1, "low": 2, "none": 3}
    prios = [order[a["priority"]] for a in actions]
    assert prios == sorted(prios)
    assert o["preparation"]["readiness"]["summary"] == "0 of 27 decided"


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


def test_standards_in_scope(signed_in: TestClient) -> None:
    std = {x["pack_id"]: x for x in overview(signed_in)["standards"]}
    assert list(std) == ["iso27001-2022", "iso9001-2015"]
    assert (std["iso27001-2022"]["in_scope"], std["iso27001-2022"]["pack_total"]) == (15, 123)
    assert (std["iso9001-2015"]["in_scope"], std["iso9001-2015"]["pack_total"]) == (12, 53)
    assert std["iso27001-2022"]["scope_note"] == "15 of 123 requirements in scope; not a full assessment"
    assert (std["iso27001-2022"]["covered"], std["iso27001-2022"]["ready"], std["iso27001-2022"]["contradicted"]) == (
        7,
        5,
        2,
    )
    assert (std["iso9001-2015"]["covered"], std["iso9001-2015"]["ready"], std["iso9001-2015"]["contradicted"]) == (
        6,
        5,
        1,
    )
    for x in std.values():
        assert sum(c["count"] for c in x["by_state"]) == x["in_scope"]
        assert len(x["requirement_keys"]) == x["in_scope"]


def test_dashboard(signed_in: TestClient) -> None:
    o = overview(signed_in)
    d = o["dashboard"]
    r = d["readiness"]
    # Ready: conform without an open contradiction. 27001: 5.2, 9.3, A.5.1, A.5.15, A.6.3; 9001: 4.3, 5.2,
    # 6.2, 9.1.2, 10.2. A.5.24, A.8.13 and 8.2.1 are covered but contradicted.
    assert (r["ready"], r["in_scope"], r["score"]) == (10, 27, 37)
    assert sum(p["count"] for p in r["parts"]) == r["in_scope"]
    assert {p["key"]: p["count"] for p in r["parts"]}["contradicted"] == 3
    assert r["verdict"].startswith("Not ready")
    assert d["gaps"] == {"major": 2, "minor": 7, "unclear": 5, "not_assessed": 0, "total": 14}
    assert d["contradictions"] == {"open": 5, "total": 5, "requirements_affected": 5}
    assert d["documents"]["seen"] == 18 and d["documents"]["unreadable"] == 1
    assert d["awaiting_decision"] == 27 + 5
    assert 1 <= len(d["blockers"]) <= 5
    assert d["blockers"][0]["priority"] == "high"
    assert d["interviews"]["questions"] == sum(len(g["questions"]) for g in o["preparation"]["questions_by_role"])


def test_documents_know_where_they_are_used(signed_in: TestClient) -> None:
    docs = {d["id"]: d for d in overview(signed_in)["documents"]}
    assert "iso9001-2015:8.4.1" in docs["N11"]["cited_by"]
    assert set(docs["D5"]["contradiction_ids"]) == {"C4", "C5"}
    assert docs["N2"]["path"] == "/Noordwal demo/Back-upprocedure.pdf"
    assert "complaint_handling" in docs["N10"]["topic_keys"]


def test_documents_due_for_review(signed_in: TestClient) -> None:
    o = overview(signed_in)
    due = {d["id"] for d in o["documents"] if d["review_due"]}
    assert due == {"N1", "N3", "N4", "N10", "N11"}  # N4 is an older version, not counted
    assert o["dashboard"]["documents"]["review_due"] == 4


def test_blockers_put_major_gaps_first(signed_in: TestClient) -> None:
    blockers = overview(signed_in)["dashboard"]["blockers"]
    keys = [b["key"] for b in blockers]
    assert keys[:2] == ["iso27001-2022:9.2.2", "iso9001-2015:9.2"]
    assert keys[2:4] == ["iso27001-2022:A.5.18", "iso9001-2015:8.4.1"]


def test_topics_know_their_requirements(signed_in: TestClient) -> None:
    topics = {t["key"]: t for t in overview(signed_in)["landscape"]["topics"]}
    assert set(topics["internal_audit"]["open_gap_keys"]) == {"iso27001-2022:9.2.2", "iso9001-2015:9.2"}
    assert "iso27001-2022:A.5.18" in topics["access_review"]["open_gap_keys"]
    assert topics["security_awareness"]["open_gap_keys"] == []


def test_triage_puts_major_before_minor_within_a_priority(signed_in: TestClient) -> None:
    reqs = overview(signed_in)["triage"]["requirements"]
    high_9001 = [r["clause"] for r in reqs if r["priority"] == "high" and r["pack_id"] == "iso9001-2015"]
    assert high_9001 == ["9.2", "8.4.1"]
    topics = {t["key"]: t for t in overview(signed_in)["landscape"]["topics"]}
    assert "iso27001-2022:6.1.2" in topics["risk_assessment"]["open_gap_keys"]
