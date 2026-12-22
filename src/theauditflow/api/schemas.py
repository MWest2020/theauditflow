"""API response models. Field names never carry the product name (it is provisional)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from theauditflow.analysis.states import ActionType, Basis, Priority, State


class Quote(BaseModel):
    document_id: str
    document_name: str
    anchor: str
    text: str  # the document's own characters, verified by code


class DecisionRecord(BaseModel):
    """One append-only row: an auditor decision, a note, or an action change."""

    field: str
    value: str | None
    note: str
    actor: str
    at: str


class Confirmation(BaseModel):
    """An auditor's verdict on the effective decision (auditor role). `outdated`: the decision changed after
    the newest confirmation, so it no longer confirms anything."""

    state: Literal["none", "confirmed", "disputed", "outdated"]
    records: list[DecisionRecord]  # oldest first


class Use(BaseModel):
    kind: Literal["requirement", "contradiction", "topic"]
    key: str


class DocumentQuote(BaseModel):
    anchor: str
    text: str
    used_by: list[Use]


class SkipCount(BaseModel):
    reason: str
    count: int


class Source(BaseModel):
    id: str
    kind: Literal["nextcloud", "drive", "folder"]
    label: str
    check_ok: bool
    can_write: bool
    seen: int
    read: int
    skipped: int
    skipped_by_reason: list[SkipCount]


class Document(BaseModel):
    id: str
    source_id: str
    path: str
    name: str
    media_type: str
    modified: str
    author: str
    status: Literal["read", "skipped", "unreadable"]
    skip_reason: str | None
    # Not changed in the year before the scan: the periodic review it claims may not have happened.
    review_due: bool
    # SHA-256 of the extracted text: lets anyone check that a quote came from this exact version.
    text_sha256: str | None
    duplicate_group: str | None
    primary: bool
    # Where this document is used, computed by the API for the drill-down.
    cited_by: list[str]  # requirement keys whose evidence quotes it
    contradiction_ids: list[str]
    topic_keys: list[str]
    source_label: str
    quotes: list[DocumentQuote]  # everything quoted from this document, by anchor, with what uses it


class DuplicateGroup(BaseModel):
    id: str
    kind: Literal["exact", "version"]
    primary_document_id: str
    document_ids: list[str]
    differences: list[str]
    # The newest primary chosen by a consultant among the members; when it differs from the current
    # primary, the choice takes effect at the next scan.
    chosen_primary_document_id: str | None = None


class Statement(BaseModel):
    text: str
    quotes: list[Quote]


class Topic(BaseModel):
    key: str
    label: str
    document_ids: list[str]
    statements: list[Statement]
    open_contradictions: int
    # Requirements whose evidence quotes the same passages, or that a contradiction on this topic touches.
    requirement_keys: list[str]
    open_gap_keys: list[str]  # those of them in a gap state (major, minor, unclear)


class SilentTopic(BaseModel):
    key: str
    label: str


class Landscape(BaseModel):
    topics: list[Topic]
    silent_topics: list[SilentTopic]
    documents_without_topic: list[str]


class Contradiction(BaseModel):
    id: str
    topic_key: str
    topic_label: str
    explanation: str
    status: Literal["open", "confirmed", "dismissed"]
    a: Quote
    b: Quote
    requirement_keys: list[str]
    priority: Priority
    priority_reason: str
    action_id: str
    decisions: list[DecisionRecord]  # oldest first; the newest status row is effective
    confirmation: Confirmation


class Requirement(BaseModel):
    key: str  # "<pack id>:<clause>": a clause number alone is ambiguous across standards
    pack_id: str
    standard_short: str
    clause: str
    theme: str
    label: str
    question: str
    documented_information_required: bool
    proposed_state: State
    effective_state: State
    decided: bool
    basis: Basis
    reason_code: str | None
    rationale: str
    quotes: list[Quote]
    searched_documents: int
    unreadable_documents: int
    contradiction_ids: list[str]
    priority: Priority
    priority_reason: str
    related_keys: list[str]  # the same clause in another standard in scope (shared structure)
    shares_documents_with: list[str]  # other requirements whose evidence quotes the same documents
    action_id: str | None
    decisions: list[DecisionRecord]  # oldest first; the newest state row is effective
    # The decision was made on a proposal whose state or quoted passages differ from the latest scan's.
    evidence_changed: bool
    confirmation: Confirmation


class Action(BaseModel):
    id: str
    type: ActionType
    priority: Priority
    priority_reason: str
    text: str
    proposed_by_ai: bool
    role: str | None
    source_type: Literal["requirement", "contradiction", "document"]
    source_key: str
    pack_id: str | None  # set when the source is a requirement
    status: Literal["open", "done", "dropped"]
    changes: list[DecisionRecord]


class Question(BaseModel):
    text: str
    requirement_key: str
    pack_id: str
    clause: str
    standard_short: str
    action_id: str
    proposed_by_ai: bool


class RoleQuestions(BaseModel):
    role: str
    label: str
    count: int
    questions: list[Question]


class OpenByPriority(BaseModel):
    priority: Priority
    count: int


class Readiness(BaseModel):
    requirements_total: int
    decided: int
    ai_proposals: int
    open_actions: list[OpenByPriority]
    summary: str


class Preparation(BaseModel):
    readiness: Readiness
    actions: list[Action]
    questions_by_role: list[RoleQuestions]
    awaiting_decision: list[str]


class StateCount(BaseModel):
    state: State
    count: int


class Triage(BaseModel):
    by_state: list[StateCount]
    requirements: list[Requirement]  # highest priority first
    open_contradiction_ids: list[str]


class StripCell(BaseModel):
    key: str
    clause: str
    state: State


class Standard(BaseModel):
    """One standard in the audit: its pack and how much of it is in scope and covered."""

    pack_id: str
    standard: str
    short_name: str
    tag: str  # shortest name for tags, e.g. "27001"
    version: str
    reviewed: bool  # pack wording checked against a licensed copy
    pack_total: int
    in_scope: int
    scope_note: str
    covered: int  # conform or not applicable
    ready: int  # covered and not linked to an open contradiction
    contradicted: int  # covered, but an open contradiction touches it (covered = ready + contradicted)
    ready_pct: int
    by_state: list[StateCount]
    open_gaps: int  # major, minor or unclear
    requirement_keys: list[str]  # in clause order
    strip: list[StripCell]  # one cell per requirement in scope, clause order


class ReadinessPart(BaseModel):
    key: Literal["ready", "contradicted", "major", "minor", "unclear", "not_assessed"]
    label: str
    count: int


class ReadinessScore(BaseModel):
    score: int  # 0-100: ready requirements over requirements in scope
    ready: int
    in_scope: int
    verdict: str
    explanation: str
    parts: list[ReadinessPart]  # add up to in_scope
    confirmed_by_auditor: int


class GapCounts(BaseModel):
    major: int
    minor: int
    unclear: int
    not_assessed: int
    total: int


class ContradictionCounts(BaseModel):
    open: int
    total: int
    requirements_affected: int


class InterviewCounts(BaseModel):
    questions: int
    roles: int
    requirements: int


class DocumentCounts(BaseModel):
    sources: int
    seen: int
    read: int
    unreadable: int
    skipped: int
    duplicates: int  # copies and older versions that are not the primary of their group
    review_due: int  # read primary documents not changed in the year before the scan


Tone = Literal["major", "minor", "ask", "covered", "neutral"]


class Target(BaseModel):
    """Where a tile leads: a view id from the screen's route table, with exact-value filters."""

    view: str
    params: dict[str, str]


class TilePart(BaseModel):
    key: str
    label: str
    value: int


class Tile(BaseModel):
    id: str
    label: str
    value: int
    of: int | None  # denominator, written "12 of 20"
    parts: list[TilePart]  # the sub-line
    tone: Tone
    target: Target


class Blocker(BaseModel):
    rank: int
    kind: Literal["requirement", "contradiction", "document"]
    key: str  # requirement key, contradiction id or document id
    title: str
    detail: str
    priority: Priority
    tone: Tone
    action_id: str
    target: Target


class Dashboard(BaseModel):
    """Where the audit stands, computed by the API; the screen only renders it."""

    readiness: ReadinessScore
    gaps: GapCounts
    contradictions: ContradictionCounts
    interviews: InterviewCounts
    documents: DocumentCounts
    awaiting_decision: int
    open_actions: list[OpenByPriority]
    blockers: list[Blocker]  # at most five, highest priority first
    tiles: list[Tile]  # in display order


class Capabilities(BaseModel):
    """What the caller may do in this workspace (their role) on this instance; the screen hides the rest."""

    role: Literal["owner", "consultant", "auditor", "viewer"]
    record_decisions: bool
    change_actions: bool
    start_scan: bool
    confirm: bool  # auditor: confirm or dispute decisions
    choose_primary: bool
    read_log: bool
    manage_members: bool
    decisions_kept: Literal["memory", "database"]
    # What a scan here calls: "fake" replays the hand-written answers; "claude_cli" is a model.
    scan_provider: str = ""


class Scan(BaseModel):
    id: str
    state: Literal["queued", "running", "succeeded", "partial", "failed", "none"]
    started_at: str
    finished_at: str | None
    provider: str
    model_ids: dict[str, str]
    llm_calls: int
    input_tokens: int
    output_tokens: int
    failed_calls: int
    reason: str | None = None  # why a scan ended partial or failed
    prompt_versions: dict[str, str] = Field(default_factory=dict)


class Links(BaseModel):
    export_xlsx: str
    # Set when sign-in is handled by the login proxy; otherwise DELETE /v1/session signs out.
    sign_out: str | None = None


class Overview(BaseModel):
    data_origin: Literal["sample", "scan"]
    data_notice: str
    display_name: str
    workspace_id: str
    workspace_name: str
    audit_id: str
    standards: list[Standard]
    dashboard: Dashboard
    capabilities: Capabilities
    scan: Scan
    sources: list[Source]
    documents: list[Document]
    duplicate_groups: list[DuplicateGroup]
    landscape: Landscape
    contradictions: list[Contradiction]
    triage: Triage
    preparation: Preparation
    links: Links


class RequirementDecisionRequest(BaseModel):
    # A new effective state, "proposal" to go back to the AI proposal, or null for a note alone.
    state: Literal["conform", "minor", "major", "unclear_interview", "not_applicable", "proposal"] | None
    note: str = Field("", max_length=2000)


class ContradictionDecisionRequest(BaseModel):
    status: Literal["open", "confirmed", "dismissed"] | None
    note: str = Field("", max_length=2000)


class ActionChangeRequest(BaseModel):
    text: str | None = Field(None, min_length=3, max_length=600)
    status: Literal["open", "done", "dropped"] | None = None
    note: str = Field("", max_length=2000)


class ConfirmationRequest(BaseModel):
    verdict: Literal["confirmed", "disputed"]
    note: str = Field("", max_length=2000)


class PrimaryRequest(BaseModel):
    note: str = Field("", max_length=2000)


class SessionRequest(BaseModel):
    password: str


class SessionInfo(BaseModel):
    actor: str
    display_name: str


RoleName = Literal["owner", "consultant", "auditor", "viewer"]


class WorkspaceInfo(BaseModel):
    id: str
    name: str
    role: RoleName


class Me(BaseModel):
    email: str
    name: str
    display_name: str  # the product's display name
    workspaces: list[WorkspaceInfo]
    can_create_workspace: bool
    sign_out: str | None


class WorkspaceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class MemberInfo(BaseModel):
    user_id: str
    email: str
    name: str
    role: RoleName
    signed_in: bool  # has signed in at least once


class MemberRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")
    role: RoleName


class RoleRequest(BaseModel):
    role: RoleName


class Event(BaseModel):
    id: int
    at: str
    actor: str
    action: str
    object_type: str
    object_id: str
    outcome: str


class EventPage(BaseModel):
    events: list[Event]  # newest first
    next_before: int | None  # pass as `before` for the next page


class Problem(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    code: str
    detail: str | None = None


# --- scans ----------------------------------------------------------------------------------------


class ScanStarted(BaseModel):
    id: str
    state: Literal["queued"]


class ScanStep(BaseModel):
    step: Literal["extract", "dedup", "claims", "landscape", "contradictions", "triage", "prepare"]
    done: int
    total: int


class ScanSourceStatus(BaseModel):
    id: str
    kind: str
    label: str
    state: Literal["queued", "running", "done", "failed"]
    check_ok: bool | None
    stop_code: str | None


class ScanDocumentStatus(BaseModel):
    id: str
    source_id: str
    path: str
    name: str
    status: Literal["queued", "reading", "read", "unreadable", "skipped", "failed"]
    skip_reason: str | None
    detail: str | None  # why it was skipped or failed, in a few words
    primary: bool


class ScanStatus(BaseModel):
    """A scan while it runs and after: step, counters per step, per source and per document."""

    id: str
    state: Literal["queued", "running", "succeeded", "partial", "failed"]
    step: str
    reason: str | None
    started_at: str
    finished_at: str | None
    started_by: str
    provider: str
    steps: list[ScanStep]
    sources: list[ScanSourceStatus]
    documents: list[ScanDocumentStatus]
    llm_calls: int
    cached_calls: int
    input_tokens: int
    output_tokens: int
    failed_calls: int
    token_budget: int
    model_ids: dict[str, str]


def read_only_capabilities(decisions_kept: Literal["memory", "database"] = "memory") -> Capabilities:
    return Capabilities(
        role="viewer",
        record_decisions=False,
        change_actions=False,
        start_scan=False,
        confirm=False,
        choose_primary=False,
        read_log=False,
        manage_members=False,
        decisions_kept=decisions_kept,
    )
