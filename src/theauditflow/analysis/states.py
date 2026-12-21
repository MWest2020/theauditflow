"""Triage states (ADR 0006) and the closed sets the rest of the code relies on."""

from __future__ import annotations

from enum import StrEnum


class State(StrEnum):
    CONFORM = "conform"
    MINOR = "minor"
    MAJOR = "major"
    UNCLEAR_INTERVIEW = "unclear_interview"
    NOT_APPLICABLE = "not_applicable"  # auditor only
    NOT_ASSESSED = "not_assessed"  # always with a reason code


PROPOSABLE = frozenset({State.CONFORM, State.MINOR, State.MAJOR, State.UNCLEAR_INTERVIEW})


class Basis(StrEnum):
    QUOTE = "quote"
    ABSENCE = "absence"


class Priority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2, Priority.NONE: 3}


class ActionType(StrEnum):
    CHANGE_DOCUMENT = "change_document"
    FIND_EVIDENCE = "find_evidence"
    INTERVIEW = "interview"
    RESOLVE_CONTRADICTION = "resolve_contradiction"
    READ_BY_HAND = "read_by_hand"
