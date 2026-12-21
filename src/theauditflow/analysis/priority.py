"""Priority is set by code from facts, never by the model (design: Priority).

One table, read top to bottom; the first row that applies wins and its wording is the reason.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from theauditflow.analysis.states import Priority, State


class Item(StrEnum):
    REQUIREMENT = "requirement"
    CONTRADICTION = "contradiction"
    UNREADABLE_DOCUMENT = "unreadable_document"


@dataclass(frozen=True)
class Facts:
    item: Item
    state: State | None = None  # effective state, for requirements
    open_contradiction: bool = False  # requirement linked to an open contradiction
    documented_information_required: bool = False
    linked_requirement: bool = False  # for contradictions


@dataclass(frozen=True)
class Rule:
    priority: Priority
    reason: str
    applies: Callable[[Facts], bool]


def _req(f: Facts, *states: State) -> bool:
    return f.item is Item.REQUIREMENT and f.state in states


RULES: tuple[Rule, ...] = (
    Rule(Priority.HIGH, "Major nonconformity proposed", lambda f: _req(f, State.MAJOR)),
    Rule(
        Priority.HIGH,
        "Minor nonconformity, and the documents contradict each other on it",
        lambda f: _req(f, State.MINOR) and f.open_contradiction,
    ),
    Rule(Priority.MEDIUM, "Minor nonconformity proposed", lambda f: _req(f, State.MINOR)),
    Rule(
        Priority.MEDIUM,
        "Looks covered, but the documents contradict each other on it",
        lambda f: _req(f, State.CONFORM, State.UNCLEAR_INTERVIEW) and f.open_contradiction,
    ),
    Rule(
        Priority.MEDIUM,
        "Unclear, and documented information is required here",
        lambda f: _req(f, State.UNCLEAR_INTERVIEW) and f.documented_information_required,
    ),
    Rule(
        Priority.MEDIUM,
        "Open contradiction not linked to any requirement",
        lambda f: f.item is Item.CONTRADICTION and not f.linked_requirement,
    ),
    Rule(Priority.MEDIUM, "Not assessed yet", lambda f: _req(f, State.NOT_ASSESSED)),
    Rule(Priority.LOW, "Unclear from the documents; ask in the interview", lambda f: _req(f, State.UNCLEAR_INTERVIEW)),
    Rule(Priority.LOW, "Document could not be read", lambda f: f.item is Item.UNREADABLE_DOCUMENT),
    Rule(Priority.NONE, "Covered, no contradiction", lambda f: _req(f, State.CONFORM)),
    Rule(Priority.NONE, "Not applicable (auditor decision)", lambda f: _req(f, State.NOT_APPLICABLE)),
)


def priority(facts: Facts) -> tuple[Priority, str]:
    if facts.item is Item.CONTRADICTION and facts.linked_requirement:
        # A contradiction linked to a requirement raises that requirement's priority instead;
        # its own resolve action takes the medium row for open contradictions.
        return Priority.MEDIUM, "Open contradiction; it also raises the linked requirement"
    for rule in RULES:
        if rule.applies(facts):
            return rule.priority, rule.reason
    raise ValueError(f"no priority rule applies to {facts}")
