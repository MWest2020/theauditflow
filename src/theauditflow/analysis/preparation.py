"""Which items need an action, and of which type: set by code (design: Audit preparation)."""

from __future__ import annotations

from theauditflow.analysis.states import ActionType, Basis, State


def action_type(state: State, basis: Basis) -> ActionType | None:
    if state in (State.MAJOR, State.MINOR):
        return ActionType.CHANGE_DOCUMENT if basis is Basis.QUOTE else ActionType.FIND_EVIDENCE
    if state is State.NOT_ASSESSED:
        return ActionType.FIND_EVIDENCE
    if state is State.UNCLEAR_INTERVIEW:
        return ActionType.INTERVIEW
    return None  # conform, not_applicable
