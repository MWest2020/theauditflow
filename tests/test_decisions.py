"""Auditor decisions and action changes: append-only, newest row effective (auditor-decisions spec)."""

from typing import Any

from fastapi.testclient import TestClient

KEY = "iso27001-2022:A.5.18"


def overview(c: TestClient) -> dict[str, Any]:
    data: dict[str, Any] = c.get("/v1/overview").json()
    return data


def req(o: dict[str, Any], key: str) -> dict[str, Any]:
    return next(r for r in o["triage"]["requirements"] if r["key"] == key)


def test_override_with_note_and_back_to_proposal(signed_in: TestClient) -> None:
    o = overview(signed_in)
    url = f"/v1/audits/{o['audit_id']}/requirements/{KEY}/decisions"
    assert o["capabilities"]["record_decisions"] is True
    r = signed_in.post(url, json={"state": "conform", "note": "Procedure updated last week."})
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["proposed_state"], body["effective_state"], body["decided"]) == ("minor", "conform", True)
    assert body["decisions"][-1]["note"] == "Procedure updated last week."
    o2 = overview(signed_in)
    assert o2["dashboard"]["readiness"]["decided_by_person"] == 1
    assert o2["dashboard"]["readiness"]["confirmed_by_auditor"] == 0  # a decision is not a confirmation
    assert f"req-{KEY}" not in {a["id"] for a in o2["preparation"]["actions"]}  # conform needs no action
    # Second thoughts: both rows stay, the newest is effective.
    body = signed_in.post(url, json={"state": "proposal", "note": "Wait for the new version."}).json()
    assert (body["effective_state"], body["decided"], len(body["decisions"])) == ("minor", False, 2)


def test_not_applicable_needs_a_note(signed_in: TestClient) -> None:
    o = overview(signed_in)
    url = f"/v1/audits/{o['audit_id']}/requirements/iso27001-2022:A.8.28/decisions"
    assert signed_in.post(url, json={"state": "not_applicable", "note": " "}).status_code == 422
    r = signed_in.post(url, json={"state": "not_applicable", "note": "No software development."})
    assert r.json()["effective_state"] == "not_applicable"
    std = {x["pack_id"]: x for x in overview(signed_in)["standards"]}["iso27001-2022"]
    assert std["covered"] == 8  # seven conform plus one not applicable


def test_unknown_requirement_and_audit(signed_in: TestClient) -> None:
    o = overview(signed_in)
    bad = signed_in.post(
        f"/v1/audits/{o['audit_id']}/requirements/iso27001-2022:A.9.9/decisions", json={"state": "conform"}
    )
    assert bad.status_code == 404
    assert signed_in.post(f"/v1/audits/nope/requirements/{KEY}/decisions", json={"state": "conform"}).status_code == 404


def test_dismissed_contradiction_leaves_the_open_list(signed_in: TestClient) -> None:
    assert signed_in.post("/v1/contradictions/C1/decisions", json={"status": "dismissed"}).status_code == 422
    r = signed_in.post(
        "/v1/contradictions/C1/decisions", json={"status": "dismissed", "note": "Same rule, worded twice."}
    )
    assert r.json()["status"] == "dismissed"
    o = overview(signed_in)
    assert "C1" not in o["triage"]["open_contradiction_ids"]
    assert req(o, KEY)["contradiction_ids"] == []
    assert next(a for a in o["preparation"]["actions"] if a["id"] == "con-C1")["status"] == "dropped"
    assert o["dashboard"]["contradictions"]["open"] == 4


def test_action_change_is_logged(signed_in: TestClient) -> None:
    o = overview(signed_in)
    url = f"/v1/audits/{o['audit_id']}/actions/con-C2/changes"
    assert signed_in.post(url, json={}).status_code == 422
    body = signed_in.post(
        url, json={"text": "Agree 30 days with IT and update the procedure.", "status": "done"}
    ).json()
    assert body["text"].startswith("Agree 30 days")
    assert body["status"] == "done"
    assert [c["field"] for c in body["changes"]] == ["text", "status"]


def test_cross_origin_write_is_refused(signed_in: TestClient) -> None:
    o = overview(signed_in)
    r = signed_in.post(
        f"/v1/audits/{o['audit_id']}/requirements/{KEY}/decisions",
        json={"state": "conform", "note": "x"},
        headers={"Origin": "https://evil.example"},
    )
    assert r.status_code == 403


def test_writes_need_a_session(client: TestClient) -> None:
    assert client.post("/v1/contradictions/C1/decisions", json={"status": "confirmed"}).status_code == 401


def test_dashboard_tiles_lead_somewhere(signed_in: TestClient) -> None:
    d = overview(signed_in)["dashboard"]
    ids = [t["id"] for t in d["tiles"]]
    assert ids[0] == "readiness" and "coverage:iso9001-2015" in ids and "awaiting" in ids
    views = {t["id"]: t["target"]["view"] for t in d["tiles"]}
    assert views["gaps_major"] == "triage.requirements"
    assert {t["id"]: t["target"]["params"] for t in d["tiles"]}["gaps_major"] == {"state": "major"}
    assert [b["rank"] for b in d["blockers"]] == list(range(1, len(d["blockers"]) + 1))
    assert all(b["target"]["view"] in {"requirement", "contradiction", "document"} for b in d["blockers"])


def test_drill_down_links(signed_in: TestClient) -> None:
    o = overview(signed_in)
    assert req(o, "iso27001-2022:9.2.2")["related_keys"] == ["iso9001-2015:9.2"]  # a sub-clause and its parent
    assert req(o, "iso27001-2022:A.5.18")["related_keys"] == []
    n5 = next(d for d in o["documents"] if d["id"] == "N5")
    uses = {(u["kind"], u["key"]) for q in n5["quotes"] for u in q["used_by"]}
    assert ("requirement", "iso9001-2015:9.3") in uses and ("topic", "management_review") in uses
    std = o["standards"][0]
    assert [c["key"] for c in std["strip"]] == std["requirement_keys"]
