"""API response models. Field names never carry the product name (it is provisional)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from theauditflow.analysis.states import ActionType, Basis, Priority, State


class Quote(BaseModel):
    document_id: str
    document_name: str
    anchor: str
    text: str  # the document's own characters, verified by code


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
    name: str
    media_type: str
    modified: str
    author: str
    status: Literal["read", "skipped", "unreadable"]
    skip_reason: str | None
    duplicate_group: str | None
    primary: bool


class DuplicateGroup(BaseModel):
    id: str
    kind: Literal["exact", "version"]
    primary_document_id: str
    document_ids: list[str]
    differences: list[str]


class Statement(BaseModel):
    text: str
    quotes: list[Quote]


class Topic(BaseModel):
    key: str
    label: str
    document_ids: list[str]
    statements: list[Statement]
    open_contradictions: int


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
    requirement_clauses: list[str]
    priority: Priority
    priority_reason: str


class Requirement(BaseModel):
    clause: str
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
    status: Literal["open", "done", "dropped"]


class Question(BaseModel):
    text: str
    clause: str
    action_id: str
    proposed_by_ai: bool


class RoleQuestions(BaseModel):
    role: str
    label: str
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
    requirements: list[Requirement]
    open_contradiction_ids: list[str]


class Pack(BaseModel):
    id: str
    version: str
    standard: str
    subset_note: str
    reviewed: bool


class Scan(BaseModel):
    id: str
    state: Literal["succeeded", "partial", "failed", "running"]
    started_at: str
    finished_at: str | None
    provider: str
    model_ids: dict[str, str]
    llm_calls: int
    input_tokens: int
    output_tokens: int
    failed_calls: int


class Links(BaseModel):
    export_xlsx: str
    # Set when sign-in is handled by the cluster's login proxy; otherwise DELETE /v1/session signs out.
    sign_out: str | None = None


class Overview(BaseModel):
    data_origin: Literal["sample", "scan"]
    data_notice: str
    display_name: str
    workspace_name: str
    audit_id: str
    pack: Pack
    scan: Scan
    sources: list[Source]
    documents: list[Document]
    duplicate_groups: list[DuplicateGroup]
    landscape: Landscape
    contradictions: list[Contradiction]
    triage: Triage
    preparation: Preparation
    links: Links


class SessionRequest(BaseModel):
    password: str


class SessionInfo(BaseModel):
    actor: str
    display_name: str


class Problem(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    code: str
    detail: str | None = None
