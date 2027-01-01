"""The overview: one payload with landscape, triage and preparation, built from a result in one shape.

Two producers fill that shape: `eval/demo/sample.yaml` (hand-written answers on the synthetic set, the
gold set; `DATA_MODE=sample`) and the scan pipeline's tables (`theauditflow.scan_overview`,
`DATA_MODE=scan`). Everything after that is computed here by code, for both: quote verification,
priority, action types, counts, ordering, readiness and the dashboard. Auditor decisions and action
changes come from the append-only log and are applied on top. A quote that does not verify is a bug
and stops the build.
"""

from __future__ import annotations

import hashlib
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any, Literal

import yaml

from theauditflow.analysis.glance import glance
from theauditflow.analysis.preparation import action_type
from theauditflow.analysis.priority import Facts, Item, priority
from theauditflow.analysis.quotes import verify_quote
from theauditflow.analysis.states import PRIORITY_ORDER, ActionType, Basis, Priority, State
from theauditflow.analysis.topics import ROLES, TOPICS, topic_label
from theauditflow.api import schemas as s
from theauditflow.decisions import DecisionLog, Row, TargetType, evidence_fingerprint
from theauditflow.packs.loader import OWN_PREFIX, Pack

SAMPLE_NOTICE = (
    "Made-up documents of a fictional company and fixed example answers. "
    "No real documents, no AI call. Do not enter customer documents."
)

REVIEW_DAYS = 365
SEVERITY = {State.MAJOR: 0, State.MINOR: 1}  # within a priority, the more severe finding first
READY_STATES = frozenset({State.CONFORM, State.NOT_APPLICABLE})
GAP_STATES = (State.MAJOR, State.MINOR, State.UNCLEAR_INTERVIEW)


def same_structure(a: str, b: str) -> bool:
    """Two main-body clause numbers at the same place in the shared structure of clauses 4 to 10: the same
    number, or one a sub-clause of the other (ISO/IEC 27001:2022 splits 9.2 into 9.2.1 and 9.2.2 where the
    ISO 9001 pack keeps 9.2). Annex A controls are not shared; past 8.1 each standard fills clause 8 with
    its own subject, so there only the same number counts."""
    if a == b:
        return not a.startswith("A.")
    if a.startswith("A.") or b.startswith("A.") or a.split(".")[0] == "8" or b.split(".")[0] == "8":
        return False
    return a.startswith(b + ".") or b.startswith(a + ".")


class SampleError(Exception):
    pass


def requirement_key(pack_id: str, clause: str) -> str:
    return f"{pack_id}:{clause}"


def _load(sample_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    raw = yaml.safe_load((sample_dir / "sample.yaml").read_text(encoding="utf-8"))
    texts: dict[str, str] = {}
    for doc in raw["documents"]:
        if "text" in doc:
            texts[doc["id"]] = (sample_dir / "documents" / "text" / doc["text"]).read_text(encoding="utf-8")
    return raw, texts


def _records(rows: list[Row]) -> list[s.DecisionRecord]:
    return [s.DecisionRecord(field=r.field, value=r.value, note=r.note, actor=r.actor, at=r.at) for r in rows]


def _confirmation(log: DecisionLog, target_type: TargetType, key: str, effective: str) -> s.Confirmation:
    """The newest confirmation counts while the decision it confirmed is still the effective one."""
    rows = log.confirmations(target_type, key)
    if not rows:
        return s.Confirmation(state="none", records=[])
    last = rows[-1]
    state = "outdated" if last.basis != effective else ("disputed" if last.value == "disputed" else "confirmed")
    return s.Confirmation(state=state, records=_records(rows))


def build_overview(
    sample_dir: Path,
    packs: dict[str, Pack],
    display_name: str,
    export_url: str,
    log: DecisionLog | None = None,
    capabilities: s.Capabilities | None = None,
    workspace_id: str = "",
    workspace_name: str | None = None,
) -> s.Overview:
    raw, texts = _load(sample_dir)
    if workspace_name is not None:
        raw = {**raw, "workspace": workspace_name}
    return build_overview_from(
        raw, texts, packs, display_name, export_url, log, capabilities, workspace_id=workspace_id
    )


def build_overview_from(
    raw: dict[str, Any],
    texts: dict[str, str],
    packs: dict[str, Pack],
    display_name: str,
    export_url: str,
    log: DecisionLog | None = None,
    capabilities: s.Capabilities | None = None,
    origin: Literal["sample", "scan"] = "sample",
    notice: str = SAMPLE_NOTICE,
    workspace_id: str = "",
) -> s.Overview:
    log = log or DecisionLog()
    docs_raw: list[dict[str, Any]] = raw["documents"]
    doc_names = {d["id"]: d["name"] for d in docs_raw}

    def quote(q: dict[str, str]) -> s.Quote:
        text = texts.get(q["doc"])
        verified = verify_quote(text, q["text"]) if text is not None else None
        if verified is None:
            raise SampleError(f"sample quote not found in {q['doc']}: {q['text']!r}")
        return s.Quote(document_id=q["doc"], document_name=doc_names[q["doc"]], anchor=q["anchor"], text=verified.text)

    # Duplicates and versions.
    group_of: dict[str, str] = {}
    primary_ids: set[str] = set()
    groups = []
    choices = log.primary_choices()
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
                chosen_primary_document_id=next((c for c in reversed(choices) if c in g["members"]), None),
            )
        )

    source_labels = {src["id"]: src["label"] for src in raw["sources"]}
    scan_day = date.fromisoformat(raw["scan"]["started_at"][:10])
    roots = {src["id"]: src.get("root", "") for src in raw["sources"]}
    documents = [
        s.Document(
            id=d["id"],
            source_id=d["source"],
            path=d.get("path") or (f"/{roots[d['source']]}/{d['name']}" if roots[d["source"]] else f"/{d['name']}"),
            name=d["name"],
            media_type=d["media_type"],
            modified=d["modified"] or "",
            author=d["author"] or "",
            status=d.get("status", "read"),
            skip_reason=d.get("skip_reason"),
            review_due=d.get("status", "read") == "read"
            and bool(d["modified"])
            and (scan_day - date.fromisoformat(d["modified"])).days > REVIEW_DAYS,
            text_sha256=hashlib.sha256(texts[d["id"]].encode("utf-8")).hexdigest() if d["id"] in texts else None,
            duplicate_group=group_of.get(d["id"]),
            primary=d["id"] in primary_ids or d["id"] not in group_of,
            cited_by=[],
            contradiction_ids=[],
            topic_keys=[],
            source_label=source_labels[d["source"]],
            quotes=[],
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

    # Contradictions: the auditor may confirm or dismiss one; a dismissed one stops counting.
    open_for_key: dict[str, list[str]] = {}
    contradictions = []
    for c in raw["contradictions"]:
        c_dec = log.effective("contradiction", c["id"], "status")
        status = c_dec.value if c_dec and c_dec.value in ("open", "confirmed", "dismissed") else "open"
        if status != "dismissed":
            for key in c["requirements"]:
                open_for_key.setdefault(key, []).append(c["id"])
        prio, reason = priority(Facts(Item.CONTRADICTION, linked_requirement=bool(c["requirements"])))
        contradictions.append(
            s.Contradiction(
                id=c["id"],
                topic_key=c["topic"],
                topic_label=topic_label(c["topic"]),
                explanation=c["explanation"],
                status=status,
                a=quote(c["a"]),
                b=quote(c["b"]),
                requirement_keys=c["requirements"],
                priority=prio if status != "dismissed" else Priority.NONE,
                priority_reason=reason if status != "dismissed" else "Dismissed by the auditor",
                action_id=f"con-{c['id']}",
                decisions=_records(log.decisions("contradiction", c["id"])),
                confirmation=_confirmation(log, "contradiction", c["id"], status),
            )
        )
    open_contradictions = [c for c in contradictions if c.status != "dismissed"]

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
                open_contradictions=sum(1 for c in open_contradictions if c.topic_key == t["topic"]),
                requirement_keys=[],
                open_gap_keys=[],
            )
        )
    spoken = {t.key for t in topics}
    silent = [s.SilentTopic(key=k, label=v) for k, v in TOPICS.items() if k not in spoken]
    with_topic = {d for t in topics for d in t.document_ids}
    without_topic = [d.id for d in documents if d.status == "read" and d.primary and d.id not in with_topic]

    # Triage, per standard in scope; the auditor's decision, when there is one, is the effective state.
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
            proposed = State(p["state"])
            decision = log.effective("requirement", key, "state")
            decided = decision is not None and decision.value != "proposal"
            effective = State(decision.value) if decision is not None and decided and decision.value else proposed
            quotes = [quote(q) for q in p["quotes"]]
            fingerprint = evidence_fingerprint(str(proposed), [(q.document_id, q.text) for q in quotes])
            changed = bool(decided and decision is not None and decision.basis and decision.basis != fingerprint)
            linked = open_for_key.get(key, [])
            prio, reason = priority(
                Facts(
                    Item.REQUIREMENT,
                    state=effective,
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
                    proposed_state=proposed,
                    effective_state=effective,
                    decided=decided,
                    basis=Basis(p["basis"]),
                    reason_code=p.get("reason_code"),
                    rationale=p["rationale"],
                    quotes=quotes,
                    searched_documents=p.get("searched", read_count),
                    unreadable_documents=p.get("unreadable", len(unreadable)),
                    contradiction_ids=linked,
                    priority=prio,
                    priority_reason=reason,
                    related_keys=[],
                    shares_documents_with=[],
                    action_id=None,
                    decisions=_records(log.decisions("requirement", key)),
                    evidence_changed=changed,
                    confirmation=_confirmation(log, "requirement", key, str(effective)),
                )
            )
    unknown_links = {k for c in raw["contradictions"] for k in c["requirements"]} - set(proposals)
    if unknown_links:
        raise SampleError(f"contradictions name requirements outside the scope: {sorted(unknown_links)}")

    # Links between requirements: the same clause in another standard (clauses 4 to 10 share their
    # structure, see same_structure), and requirements whose evidence quotes the same documents.
    docs_of = {r.key: {q.document_id for q in r.quotes} for r in requirements}
    linked_reqs = []
    for r in requirements:
        related = [
            o.key
            for o in requirements
            if o.pack_id != r.pack_id
            and same_structure(r.clause, o.clause)
            # an organisation's own standard numbers its clauses its own way: the same number is no relation
            and not r.pack_id.startswith(OWN_PREFIX)
            and not o.pack_id.startswith(OWN_PREFIX)
        ]
        shared = [o.key for o in requirements if o.key != r.key and docs_of[r.key] & docs_of[o.key]]
        linked_reqs.append(r.model_copy(update={"related_keys": related, "shares_documents_with": shared}))
    requirements = linked_reqs

    # Preparation. Action changes (text, status) come from the log; the newest value per field wins.
    def action(
        action_id: str,
        kind: ActionType,
        prio: Priority,
        reason: str,
        text: str,
        by_ai: bool,
        source_type: str,
        source_key: str,
        pack_id: str | None,
        default_status: str = "open",
    ) -> s.Action:
        new_text = log.effective("action", action_id, "text")
        new_status = log.effective("action", action_id, "status")
        return s.Action(
            id=action_id,
            type=kind,
            priority=prio,
            priority_reason=reason,
            text=new_text.value if new_text and new_text.value else text,
            proposed_by_ai=by_ai and new_text is None,
            role=None,
            source_type=source_type,
            source_key=source_key,
            pack_id=pack_id,
            status=(new_status.value if new_status and new_status.value else default_status),
            changes=_records(log.history("action", action_id)),
        )

    actions: list[s.Action] = []
    questions: dict[str, list[s.Question]] = {}
    action_of: dict[str, str] = {}
    for r in requirements:
        kind = action_type(r.effective_state, r.basis)
        if kind is None:
            continue
        p = proposals[r.key]
        action_id = f"req-{r.key}"
        action_of[r.key] = action_id
        text = p.get("action") or f"Find the evidence for {r.standard_short} {r.clause}, or ask about it."
        actions.append(
            action(action_id, kind, r.priority, r.priority_reason, text, True, "requirement", r.key, r.pack_id)
        )
        for q in p.get("questions", []):
            if q["role"] not in ROLES:
                raise SampleError(f"unknown role {q['role']!r} for {r.key}")
            questions.setdefault(q["role"], []).append(
                s.Question(
                    text=q["text"],
                    requirement_key=r.key,
                    pack_id=r.pack_id,
                    clause=r.clause,
                    standard_short=r.standard_short,
                    action_id=action_id,
                    proposed_by_ai=True,
                )
            )
    requirements = [r.model_copy(update={"action_id": action_of.get(r.key)}) for r in requirements]
    names = {d.id: d.name for d in documents}
    for c in contradictions:
        actions.append(
            action(
                c.action_id,
                ActionType.RESOLVE_CONTRADICTION,
                c.priority,
                c.priority_reason,
                f"Resolve the contradiction on {c.topic_label.lower()} between "
                f"'{names[c.a.document_id]}' and '{names[c.b.document_id]}'.",
                False,
                "contradiction",
                c.id,
                None,
                default_status="dropped" if c.status == "dismissed" else "open",
            )
        )
    for d in unreadable:
        prio, reason = priority(Facts(Item.UNREADABLE_DOCUMENT))
        actions.append(
            action(
                f"doc-{d.id}",
                ActionType.READ_BY_HAND,
                prio,
                reason,
                f"Read '{d.name}' by hand: it has no text layer, so it was not part of the review.",
                False,
                "document",
                d.id,
                None,
            )
        )
    # Open first, then priority; within a priority the more severe finding first: a major gap before a
    # minor one, a gap before a contradiction, a contradiction before an interview or a document.
    state_of = {r.key: r.effective_state for r in requirements}

    def severity(a: s.Action) -> int:
        if a.source_type == "requirement":
            return SEVERITY.get(state_of[a.source_key], 3)
        return 2 if a.source_type == "contradiction" else 4

    actions.sort(key=lambda a: (a.status != "open", PRIORITY_ORDER[a.priority], severity(a), a.id))

    open_counts = Counter(a.priority for a in actions if a.status == "open")
    open_actions = [
        s.OpenByPriority(priority=p, count=open_counts.get(p, 0))
        for p in (Priority.HIGH, Priority.MEDIUM, Priority.LOW)
    ]
    decided_count = sum(1 for r in requirements if r.decided)
    readiness = s.Readiness(
        requirements_total=len(requirements),
        decided=decided_count,
        ai_proposals=len(requirements) - decided_count,
        open_actions=open_actions,
        summary=f"{decided_count} of {len(requirements)} decided",
    )
    questions_by_role = [
        s.RoleQuestions(role=role, label=label, count=len(questions[role]), questions=questions[role])
        for role, label in ROLES.items()
        if role in questions
    ]
    undecided_contradictions = [c.id for c in contradictions if not c.decisions]
    awaiting = [r.key for r in requirements if not r.decided] + undecided_contradictions

    documents = _document_uses(documents, requirements, contradictions, topics)
    topics = _topic_links(topics, requirements, open_contradictions)
    standards = [
        _standard(packs[std["pack"]], [r for r in requirements if r.pack_id == std["pack"]]) for std in standards_raw
    ]
    dashboard = _dashboard(
        requirements, contradictions, actions, questions_by_role, documents, sources, awaiting, open_actions, standards
    )
    by_state = Counter(r.effective_state for r in requirements)

    scan = raw["scan"]
    return s.Overview(
        data_origin=origin,
        data_notice=notice,
        display_name=display_name,
        workspace_id=workspace_id,
        workspace_name=raw["workspace"],
        audit_id=raw["audit_id"],
        standards=standards,
        dashboard=dashboard,
        capabilities=capabilities or s.read_only_capabilities(),
        scan=s.Scan(
            id=scan["id"],
            state=scan["state"],
            started_at=scan["started_at"],
            finished_at=scan["finished_at"],
            provider=scan["provider"],
            model_ids=scan.get("model_ids", {}),
            llm_calls=scan.get("llm_calls", 0),
            input_tokens=scan.get("input_tokens", 0),
            output_tokens=scan.get("output_tokens", 0),
            failed_calls=scan.get("failed_calls", 0),
            reason=scan.get("reason"),
            prompt_versions=scan.get("prompt_versions", {}),
        ),
        sources=sources,
        documents=documents,
        duplicate_groups=groups,
        landscape=s.Landscape(topics=topics, silent_topics=silent, documents_without_topic=without_topic),
        contradictions=contradictions,
        triage=s.Triage(
            by_state=[s.StateCount(state=st, count=by_state.get(st, 0)) for st in State],
            # Highest priority first; within a priority, pack order then clause order (stable sort).
            requirements=sorted(
                requirements, key=lambda r: (PRIORITY_ORDER[r.priority], SEVERITY.get(r.effective_state, 3))
            ),
            open_contradiction_ids=[c.id for c in open_contradictions],
        ),
        preparation=s.Preparation(
            readiness=readiness, actions=actions, questions_by_role=questions_by_role, awaiting_decision=awaiting
        ),
        links=s.Links(export_xlsx=export_url),
        glance=glance(standards, requirements, contradictions, assessed=scan["state"] in ("succeeded", "partial")),
    )


def _document_uses(
    documents: list[s.Document],
    requirements: list[s.Requirement],
    contradictions: list[s.Contradiction],
    topics: list[s.Topic],
) -> list[s.Document]:
    """Where each document is used, and every quote taken from it (drill-down and back)."""
    uses: dict[str, dict[tuple[str, str], list[s.Use]]] = {}

    def add(q: s.Quote, use: s.Use) -> None:
        bucket = uses.setdefault(q.document_id, {}).setdefault((q.anchor, q.text), [])
        if use not in bucket:
            bucket.append(use)

    cited: dict[str, list[str]] = {}
    for r in requirements:
        for q in r.quotes:
            add(q, s.Use(kind="requirement", key=r.key))
            if r.key not in cited.setdefault(q.document_id, []):
                cited[q.document_id].append(r.key)
    in_contradiction: dict[str, list[str]] = {}
    for c in contradictions:
        for q in (c.a, c.b):
            add(q, s.Use(kind="contradiction", key=c.id))
            in_contradiction.setdefault(q.document_id, []).append(c.id)
    topics_of: dict[str, list[str]] = {}
    for tp in topics:
        for st in tp.statements:
            for q in st.quotes:
                add(q, s.Use(kind="topic", key=tp.key))
        for doc_id in tp.document_ids:
            topics_of.setdefault(doc_id, []).append(tp.key)
    return [
        d.model_copy(
            update={
                "cited_by": cited.get(d.id, []),
                "contradiction_ids": in_contradiction.get(d.id, []),
                "topic_keys": topics_of.get(d.id, []),
                "quotes": [
                    s.DocumentQuote(anchor=anchor, text=text, used_by=u)
                    for (anchor, text), u in uses.get(d.id, {}).items()
                ],
            }
        )
        for d in documents
    ]


def _topic_links(
    topics: list[s.Topic], requirements: list[s.Requirement], open_contradictions: list[s.Contradiction]
) -> list[s.Topic]:
    passages_of = {r.key: {(q.document_id, q.anchor) for q in r.quotes} for r in requirements}
    out = []
    for tp in topics:
        passages = {(q.document_id, q.anchor) for st in tp.statements for q in st.quotes}
        keys = {k for k, p in passages_of.items() if p & passages}
        keys |= {k for c in open_contradictions if c.topic_key == tp.key for k in c.requirement_keys}
        ordered = [r.key for r in requirements if r.key in keys]
        gaps = [r.key for r in requirements if r.key in keys and r.effective_state in GAP_STATES]
        out.append(tp.model_copy(update={"requirement_keys": ordered, "open_gap_keys": gaps}))
    return out


def _pct(part: int, whole: int) -> int:
    return round(100 * part / whole) if whole else 0


def _standard(pack: Pack, reqs: list[s.Requirement]) -> s.Standard:
    counts = Counter(r.effective_state for r in reqs)
    covered = sum(1 for r in reqs if r.effective_state in READY_STATES)
    ready = sum(1 for r in reqs if r.effective_state in READY_STATES and not r.contradiction_ids)
    return s.Standard(
        pack_id=pack.id,
        standard=pack.standard,
        short_name=pack.short_name,
        tag=pack.short_name.split()[-1],
        version=pack.version,
        reviewed=pack.reviewer.checked_against_licensed_copy,
        pack_total=len(pack.requirements),
        in_scope=len(reqs),
        scope_note=f"{len(reqs)} of {len(pack.requirements)} requirements in scope; not a full assessment",
        covered=covered,
        ready=ready,
        contradicted=covered - ready,
        ready_pct=_pct(ready, len(reqs)),
        by_state=[s.StateCount(state=st, count=counts.get(st, 0)) for st in State],
        open_gaps=sum(counts.get(st, 0) for st in GAP_STATES),
        requirement_keys=[r.key for r in reqs],
        strip=[s.StripCell(key=r.key, clause=r.clause, state=r.effective_state) for r in reqs],
    )


def _verdict(score: int, major: int) -> str:
    if major:
        return "Not ready: major gaps open"
    if score >= 80:
        return "Close to ready; the auditor still confirms"
    if score >= 50:
        return "Getting there"
    return "Not ready yet"


def _target(view: str, **params: str) -> s.Target:
    return s.Target(view=view, params=params)


def _dashboard(
    requirements: list[s.Requirement],
    contradictions: list[s.Contradiction],
    actions: list[s.Action],
    questions_by_role: list[s.RoleQuestions],
    documents: list[s.Document],
    sources: list[s.Source],
    awaiting: list[str],
    open_actions: list[s.OpenByPriority],
    standards: list[s.Standard],
) -> s.Dashboard:
    st = Counter(r.effective_state for r in requirements)
    ready = sum(1 for r in requirements if r.effective_state in READY_STATES and not r.contradiction_ids)
    contradicted = sum(1 for r in requirements if r.effective_state in READY_STATES and r.contradiction_ids)
    total = len(requirements)
    score = _pct(ready, total)
    major, minor, unclear = (st.get(State.MAJOR, 0), st.get(State.MINOR, 0), st.get(State.UNCLEAR_INTERVIEW, 0))
    parts = [
        s.ReadinessPart(key="ready", label="Covered, no contradiction", count=ready),
        s.ReadinessPart(key="contradicted", label="Covered, but documents contradict", count=contradicted),
        s.ReadinessPart(key="major", label="Major gap", count=major),
        s.ReadinessPart(key="minor", label="Minor gap", count=minor),
        s.ReadinessPart(key="unclear", label="Unclear: ask in interview", count=unclear),
        s.ReadinessPart(key="not_assessed", label="Not assessed", count=st.get(State.NOT_ASSESSED, 0)),
    ]
    decided = sum(1 for r in requirements if r.decided)
    confirmed = sum(1 for r in requirements if r.confirmation.state == "confirmed")
    readiness = s.ReadinessScore(
        score=score,
        ready=ready,
        in_scope=total,
        verdict=_verdict(score, major),
        explanation=(
            f"{ready} of {total} requirements in scope are covered by a verified quote (or not applicable) "
            f"and no open contradiction touches them. {decided} of {total} decided by a person, "
            f"{confirmed} confirmed by the auditor."
        ),
        parts=parts,
        confirmed_by_auditor=confirmed,
        decided_by_person=decided,
    )
    open_contra = [c for c in contradictions if c.status != "dismissed"]
    affected = {k for c in open_contra for k in c.requirement_keys}
    in_groups = [d for d in documents if d.duplicate_group is not None and not d.primary]
    due = [d for d in documents if d.review_due and d.primary]
    unreadable = sum(1 for d in documents if d.status == "unreadable")
    skipped = sum(1 for d in documents if d.status == "skipped")
    n_questions = sum(g.count for g in questions_by_role)

    def per_standard(state: State) -> list[s.TilePart]:
        return [
            s.TilePart(key=x.pack_id, label=x.short_name, value=next(c.count for c in x.by_state if c.state == state))
            for x in standards
        ]

    tiles: list[s.Tile] = [
        s.Tile(
            id="readiness",
            label="Requirements ready",
            value=ready,
            of=total,
            parts=[
                s.TilePart(key="major", label="major gaps open", value=major),
                s.TilePart(key="decided", label="decided by a person", value=decided),
                s.TilePart(key="confirmed", label="confirmed by the auditor", value=confirmed),
            ],
            tone="major" if major else "neutral",
            target=_target("report"),
        ),
        *(
            s.Tile(
                id=f"coverage:{x.pack_id}",
                label=f"{x.short_name} covered",
                value=x.covered,
                of=x.in_scope,
                parts=[
                    s.TilePart(key="ready", label="without contradiction", value=x.ready),
                    s.TilePart(key="gaps", label="open gaps", value=x.open_gaps),
                    s.TilePart(key="pack_total", label="requirements in the standard", value=x.pack_total),
                ],
                tone="neutral",
                target=_target("triage.requirements", standard=x.pack_id),
            )
            for x in standards
        ),
        s.Tile(
            id="gaps_major",
            label="Major gaps",
            value=major,
            of=None,
            parts=per_standard(State.MAJOR),
            tone="major" if major else "covered",
            target=_target("triage.requirements", state="major"),
        ),
        s.Tile(
            id="gaps_minor",
            label="Minor gaps",
            value=minor,
            of=None,
            parts=per_standard(State.MINOR),
            tone="minor" if minor else "covered",
            target=_target("triage.requirements", state="minor"),
        ),
        s.Tile(
            id="gaps_unclear",
            label="Unclear: ask",
            value=unclear,
            of=None,
            parts=per_standard(State.UNCLEAR_INTERVIEW),
            tone="ask" if unclear else "covered",
            target=_target("triage.requirements", state="unclear_interview"),
        ),
        s.Tile(
            id="contradictions",
            label="Open contradictions",
            value=len(open_contra),
            of=None,
            parts=[s.TilePart(key="requirements", label="requirements affected", value=len(affected))],
            tone="minor" if open_contra else "covered",
            target=_target("triage.contradictions"),
        ),
        s.Tile(
            id="interviews",
            label="Interviews to hold",
            value=len(questions_by_role),
            of=None,
            parts=[
                s.TilePart(key="questions", label="questions", value=n_questions),
                s.TilePart(
                    key="requirements",
                    label="requirements",
                    value=len({q.requirement_key for g in questions_by_role for q in g.questions}),
                ),
            ],
            tone="ask" if n_questions else "neutral",
            target=_target("interviews.questions"),
        ),
        s.Tile(
            id="awaiting",
            label="Awaiting a decision",
            value=len(awaiting),
            of=None,
            parts=[
                s.TilePart(key="requirements", label="requirements", value=total - decided),
                s.TilePart(
                    key="contradictions",
                    label="contradictions",
                    value=sum(1 for c in contradictions if not c.decisions),
                ),
            ],
            tone="neutral",
            target=_target("triage.requirements", decided="false"),
        ),
        s.Tile(
            id="actions",
            label="Open actions",
            value=sum(x.count for x in open_actions),
            of=None,
            parts=[s.TilePart(key=x.priority, label=f"{x.priority} priority", value=x.count) for x in open_actions],
            tone="neutral",
            target=_target("interviews.actions"),
        ),
        s.Tile(
            id="documents",
            label="Documents read",
            value=sum(x.read for x in sources),
            of=sum(x.seen for x in sources),
            parts=[
                s.TilePart(key="unreadable", label="unreadable", value=unreadable),
                s.TilePart(key="skipped", label="skipped", value=skipped),
                s.TilePart(key="duplicates", label="copies or older versions", value=len(in_groups)),
                s.TilePart(key="review_due", label="not changed in over a year", value=len(due)),
            ],
            tone="minor" if unreadable else "neutral",
            target=_target("landscape.documents"),
        ),
    ]

    req_by_key = {r.key: r for r in requirements}
    tone_of = {Priority.HIGH: "major", Priority.MEDIUM: "minor", Priority.LOW: "neutral", Priority.NONE: "neutral"}
    blockers: list[s.Blocker] = []
    for a in actions:  # open first, highest priority first
        if a.status != "open" or a.priority not in (Priority.HIGH, Priority.MEDIUM) or len(blockers) == 5:
            continue
        if a.source_type == "requirement":
            r = req_by_key[a.source_key]
            title, target = f"{r.standard_short} {r.clause} · {r.label}", _target("requirement", key=r.key)
        elif a.source_type == "contradiction":
            c = next(c for c in contradictions if c.id == a.source_key)
            title, target = f"Contradiction {c.id} · {c.topic_label}", _target("contradiction", id=c.id)
        else:
            title = next(d.name for d in documents if d.id == a.source_key)
            target = _target("document", id=a.source_key)
        blockers.append(
            s.Blocker(
                rank=len(blockers) + 1,
                kind=a.source_type,
                key=a.source_key,
                title=title,
                detail=a.priority_reason,
                priority=a.priority,
                tone=tone_of[a.priority],
                action_id=a.id,
                target=target,
            )
        )
    return s.Dashboard(
        readiness=readiness,
        gaps=s.GapCounts(
            major=major,
            minor=minor,
            unclear=unclear,
            not_assessed=st.get(State.NOT_ASSESSED, 0),
            total=major + minor + unclear + st.get(State.NOT_ASSESSED, 0),
        ),
        contradictions=s.ContradictionCounts(
            open=len(open_contra), total=len(contradictions), requirements_affected=len(affected)
        ),
        interviews=s.InterviewCounts(
            questions=n_questions,
            roles=len(questions_by_role),
            requirements=len({q.requirement_key for g in questions_by_role for q in g.questions}),
        ),
        documents=s.DocumentCounts(
            sources=len(sources),
            seen=sum(x.seen for x in sources),
            read=sum(x.read for x in sources),
            unreadable=unreadable,
            skipped=skipped,
            duplicates=len(in_groups),
            review_due=len(due),
        ),
        awaiting_decision=len(awaiting),
        open_actions=open_actions,
        blockers=blockers,
        tiles=tiles,
    )
