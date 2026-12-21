import pytest

from theauditflow.analysis.priority import RULES, Facts, Item, priority
from theauditflow.analysis.states import Priority, State

R = Item.REQUIREMENT

CASES = [
    (Facts(R, State.MAJOR), Priority.HIGH),
    (Facts(R, State.MINOR, open_contradiction=True), Priority.HIGH),
    (Facts(R, State.MINOR), Priority.MEDIUM),
    (Facts(R, State.CONFORM, open_contradiction=True), Priority.MEDIUM),
    (Facts(R, State.UNCLEAR_INTERVIEW, documented_information_required=True), Priority.MEDIUM),
    (Facts(Item.CONTRADICTION, linked_requirement=False), Priority.MEDIUM),
    (Facts(R, State.NOT_ASSESSED), Priority.MEDIUM),
    (Facts(R, State.UNCLEAR_INTERVIEW), Priority.LOW),
    (Facts(Item.UNREADABLE_DOCUMENT), Priority.LOW),
    (Facts(R, State.CONFORM), Priority.NONE),
    (Facts(R, State.NOT_APPLICABLE), Priority.NONE),
]


def test_one_case_per_rule() -> None:
    assert len(CASES) == len(RULES)


@pytest.mark.parametrize(("facts", "expected"), CASES)
def test_rule(facts: Facts, expected: Priority) -> None:
    got, reason = priority(facts)
    assert got is expected
    assert reason


def test_unclear_with_contradiction_is_medium() -> None:
    assert priority(Facts(R, State.UNCLEAR_INTERVIEW, open_contradiction=True))[0] is Priority.MEDIUM
