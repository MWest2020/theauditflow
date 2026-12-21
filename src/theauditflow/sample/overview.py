"""Sample overview: fixed example answers on the synthetic set, until the scan pipeline exists.

The answers are hand-written in `eval/demo/sample.yaml`. Everything the real pipeline will compute by
code is computed here by the same code: quote verification, priority, action types, counts, ordering
and readiness. A sample quote that does not verify is a bug and stops the process.
"""

from __future__ import annotations

import hashlib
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


def requirement_key(pack_id: str, clause: str) -> str:
    return f"{pack_id}:{clause}"


def build_overview(sample_dir: Path, packs: dict[str, Pack], display_name: str, export_url: str) -> s.Overview:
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

    roots = {src["id"]: src.get("root", "") for src in raw["sources"]}
    documents = [
        s.Document(
            id=d["id"],
            source_id=d["source"],
            path=f"/{roots[d['source']]}/{d['name']}" if roots[d["source"]] else f"/{d['name']}",
            name=d["name"],
            media_type=d["media_type"],
            modified=d["modified"],
            author=d["author"],
            status=d.get("status", "read"),
            skip_reason=d.get("skip_reason"),
            text_sha256=hashlib.sha256(texts[d["id"]].encode("utf-8")).hexdigest() if d["id"] in texts else None,
            duplicate_group=group_of.get(d["id"]),
            primary=d["id"] in primary_ids or d["id"] not in group_of,
            cited_by=[],
            contradiction_ids=[],
            topic_keys=[],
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
    open_for_key: dict[str, list[str]] = {}
    contradictions = []
    for c in raw["contradictions"]:
        for clause in c["requirements"]:
            open_for_key.setdefault(clause, []).append(c["id"])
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
                requirement_keys=c["requirements"],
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

    # Triage, per standard in scope.
    requirements: list[s.Requirement] = []
    proposals: dict[str, dict[str, Any]] = {}
    standards_raw: list[dict[str, Any]] = raw["standards"]
    for std in standards_raw:
        pack = packs[std["pack"]]
        answers: dict[str, dict[str, Any]] = std["requirements"]
        unknown = set(answers) - set(pack.by_clause())
        if unknown:
            raise SampleError(f"sample answers name clauses outside {pack.id}: {sorted(unknown)}")
        for req in pack.requirements:  # clause order of the pack
            if req.clause not in answers:
                continue
            p = answers[req.clause]
            key = requirement_key(pack.id, req.clause)
            proposals[key] = p
            state = State(p["state"])
            linked = open_for_key.get(key, [])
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
                    key=key,
                    pack_id=pack.id,
                    standard_short=pack.short_name,
                    clause=req.clause,
                    theme=req.theme,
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
    unknown_links = set(open_for_key) - set(proposals)
    if unknown_links:
        raise SampleError(f"contradictions name requirements outside the scope: {sorted(unknown_links)}")
    by_state = Counter(r.effective_state for r in requirements)
    req_by_key = {r.key: r for r in requirements}

    # Preparation.
    actions: list[s.Action] = []
    questions: dict[str, list[s.Question]] = {}
    for r in requirements:
        kind = action_type(r.effective_state, r.basis)
        if kind is None:
            continue
        p = proposals[r.key]
        action_id = f"req-{r.key}"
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
                source_key=r.key,
                status="open",
            )
        )
        for q in p.get("questions", []):
            if q["role"] not in ROLES:
                raise SampleError(f"unknown role {q['role']!r} for {r.key}")
            questions.setdefault(q["role"], []).append(
                s.Question(
                    text=q["text"],
                    requirement_key=r.key,
                    clause=r.clause,
                    standard_short=r.standard_short,
                    action_id=action_id,
                    proposed_by_ai=True,
                )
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
    open_actions = [
        s.OpenByPriority(priority=p, count=open_counts.get(p, 0))
        for p in (Priority.HIGH, Priority.MEDIUM, Priority.LOW)
    ]
    decided = sum(1 for r in requirements if r.decided)
    readiness = s.Readiness(
        requirements_total=len(requirements),
        decided=decided,
        ai_proposals=len(requirements) - decided,
        open_actions=open_actions,
        summary=f"{decided} of {len(requirements)} decided",
    )
    questions_by_role = [
        s.RoleQuestions(role=role, label=label, questions=questions[role])
        for role, label in ROLES.items()
        if role in questions
    ]
    awaiting = [r.key for r in requirements if not r.decided] + [c.id for c in contradictions]

    # Where each document is used (drill-down from evidence to document and back).
    cited: dict[str, list[str]] = {}
    for r in requirements:
        for q in r.quotes:
            if r.key not in cited.setdefault(q.document_id, []):
                cited[q.document_id].append(r.key)
    in_contradiction: dict[str, list[str]] = {}
    for c in contradictions:
        for q in (c.a, c.b):
            in_contradiction.setdefault(q.document_id, []).append(c.id)
    topics_of: dict[str, list[str]] = {}
    for tp in topics:
        for doc_id in tp.document_ids:
            topics_of.setdefault(doc_id, []).append(tp.key)
    documents = [
        d.model_copy(
            update={
                "cited_by": cited.get(d.id, []),
                "contradiction_ids": in_contradiction.get(d.id, []),
                "topic_keys": topics_of.get(d.id, []),
            }
        )
        for d in documents
    ]

    standards = [
        _standard(packs[std["pack"]], [r for r in requirements if r.pack_id == std["pack"]]) for std in standards_raw
    ]
    dashboard = _dashboard(
        requirements, contradictions, actions, questions_by_role, documents, sources, awaiting, open_actions, req_by_key
    )

    scan = raw["scan"]
    return s.Overview(
        data_origin="sample",
        data_notice=SAMPLE_NOTICE,
        display_name=display_name,
        workspace_name=raw["workspace"],
        audit_id=raw["audit_id"],
        standards=standards,
        dashboard=dashboard,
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
            requirements=sorted(requirements, key=lambda r: PRIORITY_ORDER[r.priority]),  # stable: pack, clause
            open_contradiction_ids=[c.id for c in contradictions if c.status == "open"],
        ),
        preparation=s.Preparation(
            readiness=readiness, actions=actions, questions_by_role=questions_by_role, awaiting_decision=awaiting
        ),
        links=s.Links(export_xlsx=export_url),
    )


READY_STATES = frozenset({State.CONFORM, State.NOT_APPLICABLE})


def _standard(pack: Pack, reqs: list[s.Requirement]) -> s.Standard:
    counts = Counter(r.effective_state for r in reqs)
    covered = sum(1 for r in reqs if r.effective_state in READY_STATES)
    ready = sum(1 for r in reqs if r.effective_state in READY_STATES and not r.contradiction_ids)
    gaps = sum(counts.get(st, 0) for st in (State.MAJOR, State.MINOR, State.UNCLEAR_INTERVIEW))
    return s.Standard(
        pack_id=pack.id,
        standard=pack.standard,
        short_name=pack.short_name,
        version=pack.version,
        reviewed=pack.reviewer.checked_against_licensed_copy,
        pack_total=len(pack.requirements),
        in_scope=len(reqs),
        scope_note=f"{len(reqs)} of {len(pack.requirements)} requirements in scope; not a full assessment",
        covered=covered,
        ready=ready,
        ready_pct=_pct(ready, len(reqs)),
        by_state=[s.StateCount(state=st, count=counts.get(st, 0)) for st in State],
        open_gaps=gaps,
        requirement_keys=[r.key for r in reqs],
    )


def _pct(part: int, whole: int) -> int:
    return round(100 * part / whole) if whole else 0


def _verdict(score: int, major: int) -> str:
    if major:
        return "Not ready: major gaps open"
    if score >= 80:
        return "Close to ready; the auditor still confirms"
    if score >= 50:
        return "Getting there"
    return "Not ready yet"


def _dashboard(
    requirements: list[s.Requirement],
    contradictions: list[s.Contradiction],
    actions: list[s.Action],
    questions_by_role: list[s.RoleQuestions],
    documents: list[s.Document],
    sources: list[s.Source],
    awaiting: list[str],
    open_actions: list[s.OpenByPriority],
    req_by_key: dict[str, s.Requirement],
) -> s.Dashboard:
    st = Counter(r.effective_state for r in requirements)
    ready = sum(1 for r in requirements if r.effective_state in READY_STATES and not r.contradiction_ids)
    contradicted = sum(1 for r in requirements if r.effective_state in READY_STATES and r.contradiction_ids)
    total = len(requirements)
    score = _pct(ready, total)
    parts = [
        s.ReadinessPart(key="ready", label="Covered, no contradiction", count=ready),
        s.ReadinessPart(key="contradicted", label="Covered, but documents contradict", count=contradicted),
        s.ReadinessPart(key="major", label="Major gap", count=st.get(State.MAJOR, 0)),
        s.ReadinessPart(key="minor", label="Minor gap", count=st.get(State.MINOR, 0)),
        s.ReadinessPart(key="unclear", label="Unclear: ask in interview", count=st.get(State.UNCLEAR_INTERVIEW, 0)),
        s.ReadinessPart(key="not_assessed", label="Not assessed", count=st.get(State.NOT_ASSESSED, 0)),
    ]
    readiness = s.ReadinessScore(
        score=score,
        ready=ready,
        in_scope=total,
        verdict=_verdict(score, st.get(State.MAJOR, 0)),
        explanation=(
            f"{ready} of {total} requirements in scope are covered by a verified quote (or not applicable) "
            "and no open contradiction touches them."
        ),
        parts=parts,
        confirmed_by_auditor=sum(1 for r in requirements if r.decided),
    )
    open_contra = [c for c in contradictions if c.status == "open"]
    affected = {k for c in open_contra for k in c.requirement_keys}
    in_groups = [d for d in documents if d.duplicate_group is not None and not d.primary]

    blockers: list[s.Blocker] = []
    for a in actions:  # already highest priority first
        if a.status != "open" or a.priority not in (Priority.HIGH, Priority.MEDIUM) or len(blockers) == 5:
            continue
        if a.source_type == "requirement":
            r = req_by_key[a.source_key]
            title = f"{r.standard_short} {r.clause} · {r.label}"
        elif a.source_type == "contradiction":
            c = next(c for c in contradictions if c.id == a.source_key)
            title = f"Contradiction {c.id} · {c.topic_label}"
        else:
            title = next(d.name for d in documents if d.id == a.source_key)
        blockers.append(
            s.Blocker(
                kind=a.source_type,
                key=a.source_key,
                title=title,
                detail=a.priority_reason,
                priority=a.priority,
                action_id=a.id,
            )
        )
    return s.Dashboard(
        readiness=readiness,
        gaps=s.GapCounts(
            major=st.get(State.MAJOR, 0),
            minor=st.get(State.MINOR, 0),
            unclear=st.get(State.UNCLEAR_INTERVIEW, 0),
            not_assessed=st.get(State.NOT_ASSESSED, 0),
            total=sum(st.get(x, 0) for x in (State.MAJOR, State.MINOR, State.UNCLEAR_INTERVIEW, State.NOT_ASSESSED)),
        ),
        contradictions=s.ContradictionCounts(
            open=len(open_contra), total=len(contradictions), requirements_affected=len(affected)
        ),
        interviews=s.InterviewCounts(
            questions=sum(len(g.questions) for g in questions_by_role),
            roles=len(questions_by_role),
            requirements=len({q.requirement_key for g in questions_by_role for q in g.questions}),
        ),
        documents=s.DocumentCounts(
            sources=len(sources),
            seen=sum(x.seen for x in sources),
            read=sum(x.read for x in sources),
            unreadable=sum(1 for d in documents if d.status == "unreadable"),
            skipped=sum(1 for d in documents if d.status == "skipped"),
            duplicates=len(in_groups),
        ),
        awaiting_decision=len(awaiting),
        open_actions=open_actions,
        blockers=blockers,
    )
