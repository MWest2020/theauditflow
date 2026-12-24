"""The overview in scan mode: the latest finished scan's tables, in the shape the overview builder reads.

Quotes are stored as offsets into passages; here they become the passage's own characters again, and
the builder verifies each one against the document text once more. Before the first scan every
requirement in scope is `not_assessed` with reason `not_scanned`.
"""

from __future__ import annotations

import uuid
from typing import Any

from theauditflow.analysis.topics import TOPICS
from theauditflow.api import schemas as s
from theauditflow.db import Database
from theauditflow.decisions import DecisionLog
from theauditflow.identity import workspace_name
from theauditflow.packs.loader import Pack
from theauditflow.sample.overview import build_overview_from
from theauditflow.store import get_audit

SCAN_NOTICE = (
    "Made-up documents of a fictional company, read by the scan pipeline. "
    "Source files are not stored; extracted text, quotes and metadata are. Do not enter customer documents."
)
FAKE_NOTICE = " No AI model here: the model's part replays the hand-written answers."
NOT_SCANNED = "No scan has run yet. Start a scan to assess this requirement."


def _day(value: Any) -> str:
    return value.isoformat()[:10] if value else ""


def _ts(value: Any) -> str | None:
    return value.strftime("%Y-%m-%dT%H:%M:%SZ") if value else None


def load_result(db: Database, ws: uuid.UUID, provider_label: str) -> tuple[dict[str, Any], dict[str, str]]:
    with db.tx(ws) as tx:
        audit = get_audit(tx)
        scan = tx.one(
            "select * from scan where workspace_id = %(ws)s and state in ('succeeded', 'partial') "
            "order by started_at desc limit 1"
        )
        sources = tx.all("select * from source where workspace_id = %(ws)s order by position")
        raw: dict[str, Any] = {
            "workspace": workspace_name(tx),
            "audit_id": str(audit.id),
            "sources": [],
            "documents": [],
            "duplicate_groups": [],
            "landscape": [],
            "contradictions": [],
            "standards": [],
        }
        texts: dict[str, str] = {}
        if scan is None:
            raw["scan"] = {
                "id": "",
                "state": "none",
                "started_at": "1970-01-01T00:00:00Z",
                "finished_at": None,
                "provider": provider_label,
            }
            raw["sources"] = [
                {"id": r["id"], "kind": r["kind"], "label": r["label"], "check": "unknown", "can_write": False}
                for r in sources
            ]
            raw["standards"] = [
                {
                    "pack": pack,
                    "requirements": {
                        c: {
                            "state": "not_assessed",
                            "reason_code": "not_scanned",
                            "basis": "absence",
                            "rationale": NOT_SCANNED,
                            "quotes": [],
                            "searched": 0,
                            "unreadable": 0,
                        }
                        for c in clauses
                    },
                }
                for pack, clauses in audit.scope.items()
            ]
            return raw, texts
        sid = scan["id"]
        p = {"s": sid}
        usage = tx.one(
            "select count(*) filter (where not cached) as calls, coalesce(sum(input_tokens), 0) as tin, "
            "coalesce(sum(output_tokens), 0) as tout, count(*) filter (where outcome <> 'ok') as failed "
            "from llm_call where workspace_id = %(ws)s and scan_id = %(s)s",
            p,
        )
        models = tx.all(
            "select role, min(model_id) as m from llm_call where workspace_id = %(ws)s and scan_id = %(s)s "
            "and outcome = 'ok' and not cached group by role",
            p,
        )
        scan_sources = {
            r["source_id"]: r
            for r in tx.all("select * from scan_source where workspace_id = %(ws)s and scan_id = %(s)s", p)
        }
        docs = tx.all(
            "select sd.*, d.source_id, d.path, d.name, d.media_type, d.modified, d.author from scan_document sd "
            "join document d on d.workspace_id = sd.workspace_id and d.id = sd.document_id "
            "join source src on src.workspace_id = d.workspace_id and src.id = d.source_id "
            "where sd.workspace_id = %(ws)s and sd.scan_id = %(s)s order by src.position, d.path",
            p,
        )
        versions = [d["version_id"] for d in docs if d["version_id"] is not None]
        passages = tx.all(
            "select version_id, ordinal, label, text from passage where workspace_id = %(ws)s "
            "and version_id = any(%(v)s) order by version_id, ordinal",
            {"v": versions},
        )
        groups = tx.all("select * from duplicate_group where workspace_id = %(ws)s and scan_id = %(s)s order by id", p)
        claims = {r["id"]: r for r in tx.all("select * from claim where workspace_id = %(ws)s and scan_id = %(s)s", p)}
        statements = tx.all(
            "select * from topic_statement where workspace_id = %(ws)s and scan_id = %(s)s order by topic, ordinal", p
        )
        contradictions = tx.all(
            "select * from contradiction where workspace_id = %(ws)s and scan_id = %(s)s order by topic, id", p
        )
        proposals = {
            r["requirement_key"]: r
            for r in tx.all("select * from proposal where workspace_id = %(ws)s and scan_id = %(s)s", p)
        }
        actions = {
            r["requirement_key"]: r
            for r in tx.all("select * from action_proposal where workspace_id = %(ws)s and scan_id = %(s)s", p)
        }

    passage = {(str(r["version_id"]), r["ordinal"]): r for r in passages}
    version_of = {d["document_id"]: str(d["version_id"]) for d in docs if d["version_id"] is not None}
    for d in docs:
        v = version_of.get(d["document_id"])
        if v is not None and d["status"] in ("read", "skipped"):
            parts = [r["text"] for (ver, _), r in sorted(passage.items()) if ver == v]
            if parts:
                texts[d["document_id"]] = "\n\n".join(parts)

    def quote(document_id: str, version_id: str, ordinal: int, start: int, end: int) -> dict[str, str]:
        row = passage[(str(version_id), ordinal)]
        return {"doc": document_id, "anchor": row["label"], "text": row["text"][start:end]}

    def claim_quote(cid: str) -> dict[str, str]:
        c = claims[cid]
        return quote(c["document_id"], c["version_id"], c["ordinal"], c["quote_start"], c["quote_end"])

    raw["scan"] = {
        "id": str(sid),
        "state": scan["state"],
        "started_at": _ts(scan["started_at"]),
        "finished_at": _ts(scan["finished_at"]),
        "provider": scan["provider"],
        "model_ids": {r["role"]: r["m"] for r in models},
        "llm_calls": int(usage["calls"]) if usage else 0,
        "input_tokens": int(usage["tin"]) if usage else 0,
        "output_tokens": int(usage["tout"]) if usage else 0,
        "failed_calls": int(usage["failed"]) if usage else 0,
        "reason": scan["reason"],
        "prompt_versions": scan["prompt_versions"],
    }
    raw["sources"] = [
        {
            "id": r["id"],
            "kind": r["kind"],
            "label": r["label"],
            "check": "ok" if scan_sources.get(r["id"], {}).get("check_ok") else "failed",
            "can_write": bool(scan_sources.get(r["id"], {}).get("can_write")),
        }
        for r in sources
        if r["id"] in scan_sources
    ]
    for d in docs:
        status = d["status"]
        reason = d["skip_reason"]
        if status == "failed" or status in ("queued", "reading"):
            status, reason = "skipped", reason or "fetch_error"
        raw["documents"].append(
            {
                "id": d["document_id"],
                "source": d["source_id"],
                "path": "/" + d["path"],
                "name": d["name"],
                "media_type": d["media_type"],
                "modified": _day(d["modified"]),
                "author": d["author"] or "",
                "status": status,
                "skip_reason": reason,
            }
        )
    raw["duplicate_groups"] = [
        {
            "id": g["id"],
            "kind": g["kind"],
            "primary": g["primary_document_id"],
            "members": g["document_ids"],
            "differences": g["differences"],
        }
        for g in groups
    ]
    by_topic: dict[str, list[dict[str, Any]]] = {}
    for st in statements:
        by_topic.setdefault(st["topic"], []).append(
            {"text": st["text"], "quotes": [claim_quote(c) for c in st["claim_ids"] if c in claims]}
        )
    raw["landscape"] = [{"topic": t, "statements": by_topic[t]} for t in TOPICS if t in by_topic]
    raw["contradictions"] = [
        {
            "id": c["id"],
            "topic": c["topic"],
            "explanation": c["explanation"],
            "requirements": c["requirement_keys"],
            "a": claim_quote(c["claim_a"]),
            "b": claim_quote(c["claim_b"]),
        }
        for c in contradictions
    ]
    for pack, clauses in audit.scope.items():
        answers: dict[str, Any] = {}
        for clause in clauses:
            key = f"{pack}:{clause}"
            prop = proposals.get(key)
            if prop is None:
                answers[clause] = {
                    "state": "not_assessed",
                    "reason_code": "not_scanned",
                    "basis": "absence",
                    "rationale": NOT_SCANNED,
                    "quotes": [],
                }
                continue
            act = actions.get(key)
            answers[clause] = {
                "state": prop["state"],
                "reason_code": prop["reason_code"],
                "basis": prop["basis"],
                "rationale": prop["rationale"],
                "quotes": [
                    quote(q["document_id"], q["version_id"], q["ordinal"], q["start"], q["end"]) for q in prop["quotes"]
                ],
                "searched": None,
                "action": act["text"] if act else None,
                "questions": act["questions"] if act else [],
            }
        raw["standards"].append({"pack": pack, "requirements": answers})
    read = sum(1 for d in docs if d["status"] == "read" and d["is_primary"])
    unreadable = sum(1 for d in raw["documents"] if d["status"] == "unreadable")
    for std in raw["standards"]:
        for a in std["requirements"].values():
            a["searched"], a["unreadable"] = read, unreadable
    return raw, texts


def _drop_unknown(raw: dict[str, Any], packs: dict[str, Pack]) -> None:
    """A workspace's own standard can be deleted or edited after a scan: its answers for requirements
    that no longer exist are left out of the overview (they stay in the database), and so are the links
    of contradictions to them."""
    known: set[str] = set()
    kept = []
    for std in raw["standards"]:
        pack = packs.get(std["pack"])
        if pack is None:
            continue
        clauses = pack.by_clause()
        std["requirements"] = {c: a for c, a in std["requirements"].items() if c in clauses}
        known |= {f"{pack.id}:{c}" for c in std["requirements"]}
        kept.append(std)
    raw["standards"] = kept
    for c in raw["contradictions"]:
        c["requirements"] = [k for k in c["requirements"] if k in known]


def scan_overview(
    db: Database,
    ws: uuid.UUID,
    packs: dict[str, Pack],
    display_name: str,
    export_url: str,
    log: DecisionLog,
    capabilities: s.Capabilities,
    provider_label: str,
) -> s.Overview:
    raw, texts = load_result(db, ws, provider_label)
    _drop_unknown(raw, packs)
    provider = raw["scan"]["provider"] if raw["scan"]["id"] else provider_label
    notice = SCAN_NOTICE + (FAKE_NOTICE if provider == "fake" else "")
    return build_overview_from(
        raw,
        texts,
        packs,
        display_name,
        export_url,
        log,
        capabilities,
        origin="scan",
        notice=notice,
        workspace_id=str(ws),
    )
