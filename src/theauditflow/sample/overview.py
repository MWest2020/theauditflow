"""Sample overview: fixed example answers on the synthetic set, until the scan pipeline exists.

The answers are hand-written in `eval/demo/sample.yaml`. Everything the real pipeline will compute by
code is computed here by the same code: quote verification, priority, action types, counts, ordering
and readiness. A sample quote that does not verify is a bug and stops the process.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from theauditflow.analysis.preparation import action_type
from theauditflow.analysis.priority import Facts, Item, priority
from theauditflow.analysis.quotes import verify_quote
from theauditflow.analysis.states import PRIORITY_ORDER, ActionType, Basis, Priority, State
from theauditflow.analysis.topics import ROLES, TOPICS
from theauditflow.api import schemas as s
from theauditflow.packs.loader import Pack

SAMPLE_NOTICE = (
    "Made-up documents of a fictional company and fixed example answers. "
    "No real documents, no AI call. Do not enter customer documents."
)


class SampleError(Exception):
    pass


def _load(sample_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    raw = yaml.safe_load((sample_dir / "sample.yaml").read_text(encoding="utf-8"))
    texts: dict[str, str] = {}
    for doc in raw["documents"]:
        if "text" in doc:
            texts[doc["id"]] = (sample_dir / "documents" / "text" / doc["text"]).read_text(encoding="utf-8")
    return raw, texts


def build_overview(sample_dir: Path, pack: Pack, display_name: str, export_url: str) -> s.Overview:
    raw, texts = _load(sample_dir)
    docs_raw: list[dict[str, Any]] = raw["documents"]
    doc_names = {d["id"]: d["name"] for d in docs_raw}

    def quote(q: dict[str, str]) -> s.Quote:
        text = texts.get(q["doc"])
        verified = verify_quote(text, q["text"]) if text is not None else None
        if verified is None:
            raise SampleError(f"sample quote not found in {q['doc']}: {q['text']!r}")
        return s.Quote(document_id=q["doc"], document_name=doc_names[q["doc"]], anchor=q["anchor"], text=verified.text)

    group_of: dict[str, str] = {}
    primary_ids: set[str] = set()
    groups = []
    for g in raw["duplicate_groups"]:
        for m in g["members"]:
            group_of[m] = g["id"]
        primary_ids.add(g["primary"])
        groups.append(
            s.DuplicateGroup(
                id=g["id"],
                kind=g["kind"],
                primary_document_id=g["primary"],
                document_ids=g["members"],
                differences=g["differences"],
            )
        )

    documents = [
        s.Document(
            id=d["id"],
            source_id=d["source"],
            name=d["name"],
            media_type=d["media_type"],
            modified=d["modified"],
            author=d["author"],
            status=d.get("status", "read"),
            skip_reason=d.get("skip_reason"),
            duplicate_group=group_of.get(d["id"]),
            primary=d["id"] in primary_ids or d["id"] not in group_of,
        )
        for d in docs_raw
    ]
    unreadable = [d for d in documents if d.status == "unreadable"]
    read_count = sum(1 for d in documents if d.status == "read")

    sources = []
    for src in raw["sources"]:
        mine = [d for d in documents if d.source_id == src["id"]]
        skipped = Counter(d.skip_reason for d in mine if d.status != "read")
        sources.append(
            s.Source(
                id=src["id"],
                kind=src["kind"],
                label=src["label"],
                check_ok=src["check"] == "ok",
                can_write=src["can_write"],
                seen=len(mine),
                read=sum(1 for d in mine if d.status == "read"),
                skipped=sum(skipped.values()),
                skipped_by_reason=[s.SkipCount(reason=str(r), count=c) for r, c in sorted(skipped.items())],
            )
        )

    # Contradictions, and which requirements they touch.
    open_for_clause: dict[str, list[str]] = {}
    contradictions = []
    for c in raw["contradictions"]:
        for clause in c["requirements"]:
            open_for_clause.setdefault(clause, []).append(c["id"])
        prio, reason = priority(Facts(Item.CONTRADICTION, linked_requirement=bool(c["requirements"])))
        contradictions.append(
            s.Contradiction(
                id=c["id"],
                topic_key=c["topic"],
                topic_label=TOPICS[c["topic"]],
                explanation=c["explanation"],
                status="open",
                a=quote(c["a"]),
                b=quote(c["b"]),
                requirement_clauses=c["requirements"],
                priority=prio,
                priority_reason=reason,
            )
        )

    # Landscape.
    topics = []
    for t in raw["landscape"]:
        statements = [s.Statement(text=st["text"], quotes=[quote(q) for q in st["quotes"]]) for st in t["statements"]]
        doc_ids = sorted({q.document_id for st in statements for q in st.quotes})
        topics.append(
            s.Topic(
                key=t["topic"],
                label=TOPICS[t["topic"]],
                document_ids=doc_ids,
                statements=statements,
                open_contradictions=sum(1 for c in contradictions if c.topic_key == t["topic"]),
            )
        )
    spoken = {t.key for t in topics}
    silent = [s.SilentTopic(key=k, label=v) for k, v in TOPICS.items() if k not in spoken]
    with_topic = {d for t in topics for d in t.document_ids}
    without_topic = [d.id for d in documents if d.status == "read" and d.primary and d.id not in with_topic]

    # Triage.
    proposals: dict[str, dict[str, Any]] = raw["requirements"]
    if set(proposals) != set(pack.by_clause()):
        raise SampleError("sample answers do not cover exactly the pack's clauses")
    requirements = []
    for req in pack.requirements:
        p = proposals[req.clause]
        state = State(p["state"])
        linked = open_for_clause.get(req.clause, [])
        prio, reason = priority(
            Facts(
                Item.REQUIREMENT,
                state=state,
                open_contradiction=bool(linked),
                documented_information_required=req.documented_information_required,
            )
        )
        requirements.append(
            s.Requirement(
                clause=req.clause,
                label=req.label,
                question=req.question,
                documented_information_required=req.documented_information_required,
                proposed_state=state,
                effective_state=state,
                decided=False,
                basis=Basis(p["basis"]),
                reason_code=None,
                rationale=p["rationale"],
                quotes=[quote(q) for q in p["quotes"]],
                searched_documents=read_count,
                unreadable_documents=len(unreadable),
                contradiction_ids=linked,
                priority=prio,
                priority_reason=reason,
            )
        )
    by_state = Counter(r.effective_state for r in requirements)

    # Preparation.
    actions: list[s.Action] = []
    questions: dict[str, list[s.Question]] = {}
    for r in requirements:
        kind = action_type(r.effective_state, r.basis)
        if kind is None:
            continue
        p = proposals[r.clause]
        action_id = f"req-{r.clause}"
        actions.append(
            s.Action(
                id=action_id,
                type=kind,
                priority=r.priority,
                priority_reason=r.priority_reason,
                text=p["action"],
                proposed_by_ai=True,
                role=None,
                source_type="requirement",
                source_key=r.clause,
                status="open",
            )
        )
        for q in p.get("questions", []):
            questions.setdefault(q["role"], []).append(
                s.Question(text=q["text"], clause=r.clause, action_id=action_id, proposed_by_ai=True)
            )
    names = {d.id: d.name for d in documents}
    for c in contradictions:
        actions.append(
            s.Action(
                id=f"con-{c.id}",
                type=ActionType.RESOLVE_CONTRADICTION,
                priority=c.priority,
                priority_reason=c.priority_reason,
                text=f"Resolve the contradiction on {c.topic_label.lower()} between "
                f"'{names[c.a.document_id]}' and '{names[c.b.document_id]}'.",
                proposed_by_ai=False,
                role=None,
                source_type="contradiction",
                source_key=c.id,
                status="open",
            )
        )
    for d in unreadable:
        prio, reason = priority(Facts(Item.UNREADABLE_DOCUMENT))
        actions.append(
            s.Action(
                id=f"doc-{d.id}",
                type=ActionType.READ_BY_HAND,
                priority=prio,
                priority_reason=reason,
                text=f"Read '{d.name}' by hand: it has no text layer, so it was not part of the review.",
                proposed_by_ai=False,
                role=None,
                source_type="document",
                source_key=d.id,
                status="open",
            )
        )
    actions.sort(key=lambda a: (PRIORITY_ORDER[a.priority], a.source_type != "contradiction", a.id))

    open_counts = Counter(a.priority for a in actions if a.status == "open")
    decided = sum(1 for r in requirements if r.decided)
    readiness = s.Readiness(
        requirements_total=len(requirements),
        decided=decided,
        ai_proposals=len(requirements) - decided,
        open_actions=[
            s.OpenByPriority(priority=p, count=open_counts.get(p, 0))
            for p in (Priority.HIGH, Priority.MEDIUM, Priority.LOW)
        ],
        summary=f"{decided} of {len(requirements)} decided",
    )
    questions_by_role = [
        s.RoleQuestions(role=role, label=label, questions=questions[role])
        for role, label in ROLES.items()
        if role in questions
    ]
    awaiting = [r.clause for r in requirements if not r.decided] + [c.id for c in contradictions]

    scan = raw["scan"]
    return s.Overview(
        data_origin="sample",
        data_notice=SAMPLE_NOTICE,
        display_name=display_name,
        workspace_name=raw["workspace"],
        audit_id=raw["audit_id"],
        pack=s.Pack(
            id=pack.id,
            version=pack.version,
            standard=pack.standard,
            subset_note=pack.subset_note,
            reviewed=pack.reviewer.checked_against_licensed_copy,
        ),
        scan=s.Scan(
            id=scan["id"],
            state=scan["state"],
            started_at=scan["started_at"],
            finished_at=scan["finished_at"],
            provider=scan["provider"],
            model_ids={},
            llm_calls=0,
            input_tokens=0,
            output_tokens=0,
            failed_calls=0,
        ),
        sources=sources,
        documents=documents,
        duplicate_groups=groups,
        landscape=s.Landscape(topics=topics, silent_topics=silent, documents_without_topic=without_topic),
        contradictions=contradictions,
        triage=s.Triage(
            by_state=[s.StateCount(state=st, count=by_state.get(st, 0)) for st in State],
            requirements=sorted(requirements, key=lambda r: PRIORITY_ORDER[r.priority]),
            open_contradiction_ids=[c.id for c in contradictions if c.status == "open"],
        ),
        preparation=s.Preparation(
            readiness=readiness, actions=actions, questions_by_role=questions_by_role, awaiting_decision=awaiting
        ),
        links=s.Links(export_xlsx=export_url),
    )
