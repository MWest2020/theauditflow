"""Property tests for the quote normalisation `N` (add-demo task 3.4): idempotent, and its offset map
leads back to the passage's own characters."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from theauditflow.analysis.quotes import MIN_QUOTE_CHARS, normalise, verify_quote

# Plain letters and digits, the characters N rewrites or removes, and characters NFKC changes.
CODES = (
    [ord(c) for c in "aeinorstAEN019 .,;:\n\r\t-"]
    + [0x00AD, 0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF]  # soft hyphen, zero-width characters
    + [0x2018, 0x2019, 0x201C, 0x201D, 0x201E, 0x00AB, 0x00BB, 0x2013, 0x2014, 0x2212]  # quotes and dashes
    + [0x0301, 0x0308, 0x00E9, 0x00EB]  # combining marks and composed letters
    + [0xFB01, 0xFF21, 0x00A0, 0x2028, 0x2003, 0x00BD]  # fi ligature, fullwidth A, spaces, line separator, 1/2
)
TRICKY = "".join(chr(c) for c in CODES)
texts = st.text(alphabet=st.sampled_from(TRICKY), max_size=200)
PROFILE = settings(max_examples=400, deadline=None)


@PROFILE
@given(texts)
def test_normalise_is_idempotent(text: str) -> None:
    once = normalise(text).text
    assert normalise(once).text == once


@PROFILE
@given(texts)
def test_offsets_are_ordered_and_inside_the_text(text: str) -> None:
    n = normalise(text)
    assert len(n.starts) == len(n.ends) == len(n.text)
    for a, b in zip(n.starts, n.ends, strict=True):
        assert 0 <= a < b <= len(text)
    assert list(n.starts) == sorted(n.starts)
    assert not n.text.startswith(" ") and not n.text.endswith(" ") and "  " not in n.text


@PROFILE
@given(texts, st.data())
def test_a_normalised_slice_maps_back_to_the_original(text: str, data: st.DataObject) -> None:
    n = normalise(text)
    if not n.text.strip():
        return
    i = data.draw(st.integers(0, len(n.text) - 1))
    j = data.draw(st.integers(i + 1, len(n.text)))
    piece = n.text[i:j].strip()
    if not piece:
        return
    a, b = n.original_span(i, j)
    # The original characters behind the slice normalise to text that holds the slice. Not always equal:
    # one original character can expand to several ("fi" ligature, "1/2"); its span is the whole character.
    assert piece in normalise(text[a:b]).text


@PROFILE
@given(texts, st.data())
def test_every_long_enough_slice_verifies_as_the_passage_own_text(text: str, data: st.DataObject) -> None:
    n = normalise(text)
    if len(n.text) < MIN_QUOTE_CHARS:
        return
    i = data.draw(st.integers(0, len(n.text) - MIN_QUOTE_CHARS))
    j = data.draw(st.integers(i + MIN_QUOTE_CHARS, len(n.text)))
    quote = n.text[i:j]
    got = verify_quote(text, quote)
    if len(quote.strip()) < MIN_QUOTE_CHARS:
        return
    assert got is not None
    assert got.text == text[got.start : got.end]
    assert normalise(quote).text in normalise(got.text).text
