import pytest

from theauditflow.analysis.quotes import normalise, verify_quote

PASSAGE = "Back-ups worden 14 dagen\n  bewaard op een “aparte” locatie. Infor-\nmatie­beveiliging is belangrijk."


@pytest.mark.parametrize("text", [PASSAGE, "áb  c", "—x​ y\n", "", "   ", "é́"])
def test_normalise_is_idempotent(text: str) -> None:
    once = normalise(text).text
    assert normalise(once).text == once


def test_whitespace_and_typographic_quotes() -> None:
    v = verify_quote(PASSAGE, 'Back-ups worden 14 dagen bewaard op een "aparte" locatie.')
    assert v is not None
    assert v.text == PASSAGE[v.start : v.end]
    assert "“" in v.text  # the stored text is the passage's own characters


def test_hyphen_across_line_break_and_soft_hyphen() -> None:
    v = verify_quote(PASSAGE, "Informatiebeveiliging is belangrijk.")
    assert v is not None and v.text.startswith("Infor-")


def test_not_found_and_length_limits() -> None:
    assert verify_quote(PASSAGE, "Back-ups worden 30 dagen bewaard op een aparte locatie.") is None
    assert verify_quote(PASSAGE, "14 dagen") is None  # under 20 characters
    assert verify_quote("x" * 1000, "x" * 601) is None


def test_no_case_folding() -> None:
    assert verify_quote(PASSAGE, "back-ups worden 14 dagen bewaard") is None


def test_offsets_map_back() -> None:
    n = normalise(PASSAGE)
    for i in range(len(n.text)):
        a, b = n.original_span(i, i + 1)
        assert 0 <= a < b <= len(PASSAGE)
