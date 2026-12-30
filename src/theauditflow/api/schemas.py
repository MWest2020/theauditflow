"""API response models. Field names never carry the product name (it is provisional)."""

from __future__ import annotations

import re
from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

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
    # Our question for a starter pack; the requirement text for a workspace's own standard, empty when the
    # owner has not opened that text to the caller's role (question_hidden).
    question: str
    question_hidden: bool = False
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
    confirmed_by_auditor: int  # the auditor's confirmation is current (not disputed, not outdated)
    decided_by_person: int  # a person's decision, not only a proposal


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


class GlanceCheck(BaseModel):
    """One condition of the readiness rule (analysis.glance): holds or not, and where the failures are."""

    key: Literal["major", "must_have", "contradictions", "unclear", "undecided", "disputed"]
    label: str  # the condition, in words
    ok: bool
    count: int  # how many items fail it
    detail: str  # the failure in words, or the condition when it holds
    target: Target | None  # the list of what fails it


class GlanceNumber(BaseModel):
    key: str
    label: str
    value: int
    of: int | None


class StandardVerdict(BaseModel):
    pack_id: str
    standard: str
    short_name: str
    verdict: Literal["in_control", "not_yet", "unknown"]
    label: str
    summary: str
    checks: list[GlanceCheck]  # in rule order; empty when there is nothing to judge
    numbers: list[GlanceNumber]
    in_scope: int
    target: Target  # what is not in order: the dashboard
    list_target: Target  # every requirement of this standard


class Glance(BaseModel):
    """In one look: is the organisation in control, per standard. Readiness, not certification."""

    verdict: Literal["in_control", "not_yet", "unknown"]  # the worst of the standards
    label: str
    summary: str
    notice: str
    rule_version: str
    rule: list[str]  # the rule in words, as the code applies it
    standards: list[StandardVerdict]


class AuditPlan(BaseModel):
    """The planned external audit of this workspace: when, by whom, what. Empty until someone plans it."""

    planned_on: str | None  # ISO date
    days_to_go: int | None  # negative once the date has passed
    auditor_name: str
    auditor_org: str
    scope_note: str
    updated_at: str | None
    updated_by: str | None


class AuditPlanRequest(BaseModel):
    planned_on: date | None = None
    auditor_name: str = Field("", max_length=120)
    auditor_org: str = Field("", max_length=120)
    scope_note: str = Field("", max_length=600)


class OrgStyle(BaseModel):
    """The organisation's look: display name, logo and primary colour per theme (checked for contrast)."""

    display_name: str  # falls back to the workspace name
    accent: str | None  # "#rrggbb", light theme; None: the product default
    accent_ink: str | None  # text on the accent, light theme
    accent_dark: str | None  # dark theme: given, or derived from `accent`
    accent_ink_dark: str | None
    accent_dark_derived: bool
    logo_url: str | None  # changes when the logo changes
    logo_type: str | None
    updated_at: str | None
    updated_by: str | None


class OrgStyleRequest(BaseModel):
    display_name: str = Field("", max_length=80)
    accent: str | None = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")
    accent_dark: str | None = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")


class LogoRequest(BaseModel):
    content_type: Literal["image/png", "image/jpeg", "image/svg+xml"]
    data_base64: str = Field(min_length=4, max_length=280_000)


class ContrastPair(BaseModel):
    theme: Literal["light", "dark"]
    pair: str  # e.g. "link on page background"
    foreground: str
    background: str
    ratio: float
    ok: bool


class ContrastReport(BaseModel):
    ok: bool
    accent: str | None
    accent_dark: str | None
    pairs: list[ContrastPair]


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
    plan_audit: bool = False  # set the planned audit date, auditor and scope
    manage_style: bool = False  # the organisation's name, logo and colour
    decisions_kept: Literal["memory", "database"]
    # What a scan here calls: "fake" replays the hand-written answers; "claude_cli" is a model.
    scan_provider: str = ""
    # Where model calls go: "local" (nothing leaves the instance) or "cloud"; "" when this instance does
    # not scan. With a cloud model the screen proposes masking when the instance can mask.
    scan_location: Literal["local", "cloud", ""] = ""
    masking_available: bool = False  # this instance has a masking key and a recogniser
    masking_on: bool = False  # the owner switched masking on for this workspace: every scan masks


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
    glance: Glance
    audit_plan: AuditPlan | None = None  # set per request
    style: OrgStyle | None = None  # set per request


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


class StartScanRequest(BaseModel):
    """`full` reads and calls the model; `ingest` reads only, without any model call, and ends `ingested`
    (the model step follows on request). `masking`: this scan's choice; none keeps the workspace setting.
    `off` is refused when the owner switched masking on."""

    mode: Literal["full", "ingest"] = "full"
    masking: Literal["on", "off"] | None = None


class ModelStepRequest(BaseModel):
    """The model step of an ingested scan, with this scan's masking choice (none: the workspace setting)."""

    masking: Literal["on", "off"] | None = None


class ScanStep(BaseModel):
    step: Literal["extract", "dedup", "mask", "claims", "landscape", "contradictions", "triage", "prepare"]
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
    duplicate_group: str | None = None  # the copy or version group it belongs to


class ScanStatus(BaseModel):
    """A scan while it runs and after: step, counters per step, per source and per document."""

    id: str
    state: Literal["queued", "running", "ingested", "succeeded", "partial", "failed"]
    step: str
    reason: str | None
    started_at: str
    finished_at: str | None
    started_by: str
    provider: str
    mode: Literal["full", "ingest"] = "full"
    model_requested_by: str | None = None  # who started the model step of an ingest scan
    model_requested_at: str | None = None
    masking_choice: Literal["on", "off"] | None = None
    estimate_tokens: int | None = None  # the model step's estimate, before any call
    cost_usd: float = 0.0  # billed model calls of this scan at list price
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
    masking: MaskingReport | None = None  # the scan's masking report when the workspace masked
    # Chapters whose findings are stored, of the chapters in scope (0 of 0 before the triage step). Their
    # findings: GET .../scans/{scan_id}/chapters.
    chapters_ready: int = 0
    chapters_total: int = 0


class ChapterFinding(BaseModel):
    """The scan's proposal for one requirement. No priority and no decision: those are in the overview,
    once the scan has ended."""

    key: str
    clause: str
    label: str
    state: State
    reason_code: str | None
    basis: Basis
    rationale: str
    quotes: list[Quote]


class ScanChapter(BaseModel):
    pack_id: str
    standard_short: str
    chapter: str
    requirements: int
    ready: bool  # every requirement of the chapter is triaged; before that `findings` is empty
    findings: list[ChapterFinding]


class ScanChapters(BaseModel):
    """Findings per chapter, each chapter as soon as it is triaged. `provisional` until the scan has ended
    `succeeded` or `partial`; the overview, readiness and export never use provisional findings."""

    scan_id: str
    state: Literal["queued", "running", "ingested", "succeeded", "partial", "failed"]
    provisional: bool
    chapters: list[ScanChapter]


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


# --- own standards (bring your own standard) and the audit scope ------------------------------------

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ud800-\udfff]")


def _no_control(v: str) -> str:
    """Control characters and lone surrogates cannot be stored (PostgreSQL refuses NUL): refused as invalid."""
    if _CONTROL.search(v):
        raise ValueError("control characters are not allowed")
    return v


Text = Annotated[str, AfterValidator(_no_control)]


class OwnRequirementItem(BaseModel):
    """One requirement of a workspace's own standard, as extracted and as the customer reviewed it."""

    clause: Text = Field(min_length=1, max_length=24)
    theme: Text = Field(min_length=3, max_length=60)
    label: Text = Field(min_length=3, max_length=80)
    text: Text = Field(min_length=10, max_length=4000)
    documented_information_required: bool
    included: bool = True


class OwnStandardInfo(BaseModel):
    id: str
    name: str
    short_name: str
    status: Literal["draft", "active"]
    revision: int
    source_name: str
    requirements_total: int
    requirements_included: int
    in_scope: int  # requirements of this standard in the audit scope
    licence_confirmed_by: str | None
    licence_confirmed_at: str | None
    updated_by: str
    updated_at: str


class OwnRequirementView(BaseModel):
    """One requirement as the API returns it. `text` is empty when the caller's role may not read it."""

    clause: str
    theme: str
    label: str
    text: str
    documented_information_required: bool
    included: bool


class OwnStandardDetail(OwnStandardInfo):
    requirements: list[OwnRequirementView]
    # True when the owner has not opened the full text to the caller's role: number and title only.
    text_hidden: bool = False
    notes: list[str] = []  # what the import skipped or cut, right after an upload


class NormTextAccess(BaseModel):
    """Who in this workspace may read the full text of its own standards; the owner decides.
    `editors`: owner and consultant (the default). `all_members`: also auditor and viewer."""

    readers: Literal["editors", "all_members"]
    you_see_text: bool  # whether the caller's role may read it under this setting


class NormTextAccessRequest(BaseModel):
    readers: Literal["editors", "all_members"]


class StarterPack(BaseModel):
    """A pack shipped with the product: our own questions, no text of the standard."""

    id: str
    standard: str
    short_name: str
    requirements_total: int
    in_scope: int


class StandardsList(BaseModel):
    own: list[OwnStandardInfo]
    starter: list[StarterPack]


class OwnStandardImportRequest(BaseModel):
    file_name: Text = Field(min_length=1, max_length=200)
    content_type: str = Field("", max_length=200)
    data_base64: str = Field(min_length=4, max_length=7_000_000)  # 5 MB file
    name: Text = Field("", max_length=120)  # empty: the document's own title


class OwnStandardSaveRequest(BaseModel):
    name: Text = Field(min_length=3, max_length=120)
    short_name: Text = Field(min_length=3, max_length=20)
    revision: int  # the revision the editor started from
    requirements: list[OwnRequirementItem] = Field(min_length=1, max_length=1000)


class OwnStandardActivateRequest(BaseModel):
    licence_confirmed: bool
    revision: int  # the revision the person confirming the licence has looked at


class ScopeRequestItem(BaseModel):
    pack: str = Field(min_length=2, max_length=48)
    clauses: list[str] | None = Field(None, max_length=1000)  # None: every requirement switched on


class ScopeRequest(BaseModel):
    items: list[ScopeRequestItem] = Field(min_length=1, max_length=50)


class ScopeEntry(BaseModel):
    pack: str
    standard: str
    short_name: str
    own: bool
    clauses: list[str]
    total: int


class ScopeInfo(BaseModel):
    audit_id: str
    items: list[ScopeEntry]


# --- masking before the model (ADR 0014) ------------------------------------------------------------


class MaskingEntry(BaseModel):
    """One dictionary term (always replaced) or never-mask term (recogniser layer only)."""

    id: int
    list: Literal["dictionary", "never_mask"]
    term: str
    kind: str  # placeholder type of a dictionary term; empty on the never-mask list
    pattern: bool
    case_sensitive: bool
    whole_word: bool
    created_by: str
    created_at: str


class MaskingInfo(BaseModel):
    """The workspace's masking: the owner's on/off choice, whether this instance can mask, and the lists.
    The lists are shown to the roles that may edit them (owner, consultant)."""

    enabled: bool
    available: bool  # a key secret and a recogniser are configured on this instance
    recogniser: str  # the recogniser's version, or "" when none is configured
    patterns: str
    version: int
    may_switch: bool  # the caller is the owner
    may_edit: bool  # the caller may edit the lists
    dictionary: list[MaskingEntry]
    never_mask: list[MaskingEntry]


class MaskingSettingRequest(BaseModel):
    enabled: bool


class MaskingEntryRequest(BaseModel):
    list: Literal["dictionary", "never_mask"]
    term: Text = Field(min_length=1, max_length=200)
    kind: str = Field("", max_length=24)
    pattern: bool = False
    case_sensitive: bool = False
    whole_word: bool = True


class MaskingTestRequest(BaseModel):
    text: Text = Field(min_length=1, max_length=20_000)


class MaskingTestResult(BaseModel):
    """A sample text masked with the workspace's current lists; nothing is stored, no model is called."""

    masked: str
    counts: dict[str, int]
    recogniser_used: bool
    note: str | None


class MaskingReport(BaseModel):
    """A scan's masking report: counts only, never a masked value. `preview`: counted during an
    ingest-only scan, nothing was sent."""

    scan_id: str
    enabled: bool
    preview: bool = False
    stopped: str | None
    by_type: dict[str, int]
    by_layer: dict[str, int]
    by_entry: dict[str, int]  # dictionary entry id -> hits
    by_document: dict[str, int]  # document id -> masked spans
    placeholders: int
    never_mask_used: int
    unknown_references: int
    unbracketed_restored: int  # the request's own placeholders, back from the model with a bracket lost
    refused_requests: int
    items_refused: int
    quotes_cut_by_placeholder: int
    dictionary_version: int | None
    versions: dict[str, str]


class ModelViewPassage(BaseModel):
    document_id: str
    document_name: str
    document_name_sent: str
    label: str
    label_sent: str
    original: str
    masked: str


class ModelView(BaseModel):
    """The passages a finding cites, as the model received them next to the original."""

    requirement_key: str
    scan_id: str | None
    masked: bool  # the scan masked; otherwise the model saw the original text
    available: bool
    note: str | None
    passages: list[ModelViewPassage]


ScanStatus.model_rebuild()
