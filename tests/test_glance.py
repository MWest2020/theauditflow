"""The at-a-glance verdict (docs/reference/glance-rule.md): the rule as code, per condition."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from theauditflow.analysis.glance import CHECKS, RULE_VERSION, glance
from theauditflow.analysis.states import Basis, Priority, State
from theauditflow.api import schemas as s

PACK = "iso27001-2022"


def req(clause: str, state: State = State.CONFORM, **kw: Any) -> s.Requirement:
    base: dict[str, Any] = {
        "key": f"{PACK}:{clause}",
        "pack_id": PACK,
        "standard_short": "ISO 27001",
        "clause": clause,
        "theme": "",
        "label": clause,
        "question": "",
        "documented_information_required": False,
        "proposed_state": state,
        "effective_state": state,
        "decided": True,
        "basis": Basis.QUOTE,
        "reason_code": None,
        "rationale": "",
        "quotes": [],
        "searched_documents": 1,
        "unreadable_documents": 0,
        "contradiction_ids": [],
        "priority": Priority.NONE,
        "priority_reason": "",
        "related_keys": [],
        "shares_documents_with": [],
        "action_id": None,
        "decisions": [],
        "evidence_changed": False,
        "confirmation": s.Confirmation(state="none", records=[]),
    }
    base.update(kw)
    return s.Requirement(**base)


def std(n: int) -> s.Standard:
    return s.Standard(
        pack_id=PACK,
        standard="ISO/IEC 27001:2022",
        short_name="ISO 27001",
        tag="27001",
        version="1",
        reviewed=False,
        pack_total=n,
        in_scope=n,
        scope_note="",
        covered=0,
        ready=0,
        contradicted=0,
        ready_pct=0,
        by_state=[],
        open_gaps=0,
        requirement_keys=[],
        strip=[],
    )


def quote() -> s.Quote:
    return s.Quote(document_id="D1", document_name="d", anchor="p1", text="x")


def contradiction(keys: list[str], status: str = "open") -> s.Contradiction:
    return s.Contradiction(
        id="C1",
        topic_key="t",
        topic_label="t",
        explanation="",
        status=status,  # type: ignore[arg-type]
        a=quote(),
        b=quote(),
        requirement_keys=keys,
        priority=Priority.HIGH,
        priority_reason="",
        action_id="a",
        decisions=[],
        confirmation=s.Confirmation(state="none", records=[]),
    )


def verdict(reqs: list[s.Requirement], cons: list[s.Contradiction] | None = None, assessed: bool = True) -> Any:
    return glance([std(len(reqs))], reqs, cons or [], assessed).standards[0]


def test_all_conditions_hold_is_in_control() -> None:
    v = verdict([req("5.1"), req("5.2", State.NOT_APPLICABLE), req("5.3", State.MINOR)])
    assert v.verdict == "in_control" and all(c.ok for c in v.checks)
    assert [c.key for c in v.checks] == [k for k, _ in CHECKS]
    assert next(n for n in v.numbers if n.key == "minor").value == 1  # minor gaps are counted, not blocking


@pytest.mark.parametrize(
    ("failing", "reqs", "cons"),
    [
        ("major", [req("5.1", State.MAJOR)], []),
        ("must_have", [req("5.1", State.MINOR, documented_information_required=True)], []),
        ("contradictions", [req("5.1")], [contradiction([f"{PACK}:5.1"])]),
        ("unclear", [req("5.1", State.UNCLEAR_INTERVIEW)], []),
        ("undecided", [req("5.1", decided=False)], []),
        (
            "disputed",
            [req("5.1", confirmation=s.Confirmation(state="disputed", records=[]))],
            [],
        ),
    ],
)
def test_each_failing_condition_gives_not_yet(failing: str, reqs: list[s.Requirement], cons: list[Any]) -> None:
    v = verdict(reqs, cons)
    assert v.verdict == "not_yet"
    bad = [c for c in v.checks if not c.ok]
    assert failing in {c.key for c in bad}
    assert all(c.target is not None and c.count > 0 for c in bad)


def test_dismissed_contradiction_and_other_standards_do_not_count() -> None:
    v = verdict([req("5.1")], [contradiction([f"{PACK}:5.1"], "dismissed"), contradiction(["iso9001-2015:7.5"])])
    assert v.verdict == "in_control"


def test_unknown_without_assessment_or_with_too_much_not_assessed() -> None:
    assert verdict([req("5.1")], assessed=False).verdict == "unknown"
    reqs = [req("5.1", State.NOT_ASSESSED), req("5.2"), req("5.3"), req("5.4")]
    assert verdict(reqs).verdict == "unknown"  # 1 of 4 is more than 20%
    assert verdict([*reqs, req("5.5"), req("5.6")]).verdict == "not_yet"  # 1 of 6 is less; and not assessed fails


def test_overall_is_the_worst_standard() -> None:
    g = glance([std(1)], [req("5.1", State.MAJOR)], [], True)
    assert (g.verdict, g.rule_version) == ("not_yet", RULE_VERSION)
    assert "not a certificate" in g.notice and g.label == "Not yet in control"


def test_sample_overview_carries_the_glance(signed_in: TestClient) -> None:
    o = signed_in.get("/v1/overview").json()
    g = o["glance"]
    assert g["verdict"] == "not_yet" and len(g["standards"]) == len(o["standards"])
    for v in g["standards"]:
        assert v["verdict"] == "not_yet"
        failing = {c["key"] for c in v["checks"] if not c["ok"]}
        assert {"major", "undecided"} <= failing
        must = next(c for c in v["checks"] if c["key"] == "must_have")
        assert must["target"]["params"]["keys"].count(":") == must["count"]
