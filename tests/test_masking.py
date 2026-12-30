"""Masking before the model (ADR 0014, openspec/changes/add-pseudonymisation): layers, placeholders,
offset map, quotes under masking, restoration, the provider-port guard and the recogniser adapter."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from theauditflow.analysis import pipeline as pl
from theauditflow.analysis.states import State
from theauditflow.llm.fake import FakeProvider
from theauditflow.llm.port import LlmError, LlmRequest, MaskingRefused, Role
from theauditflow.masking import placeholders as ph
from theauditflow.masking.apply import SCAFFOLD, scaffold_hit
from theauditflow.masking.detector import Found, MaskingUnavailable, OpenAnonymiserDetector, StaticDetector
from theauditflow.masking.dictionary import DictEntry, Dictionary, DictionaryError, compile_entry
from theauditflow.masking.guard import GuardedProvider
from theauditflow.masking.mask import Masker, MaskingCollision
from theauditflow.masking.patterns import find, is_valid_bsn, is_valid_iban
from theauditflow.packs.loader import PackRequirement

KEY = b"k" * 32
OTHER = b"o" * 32


def masker(entries: list[DictEntry] | None = None, never: list[str] | None = None, key: bytes = KEY) -> Masker:
    return Masker(key, Dictionary(entries or []), never or [])


# --- placeholders ---------------------------------------------------------------------------------


def test_placeholder_is_stable_per_workspace_and_differs_between_workspaces() -> None:
    a = ph.placeholder_for(KEY, "PERSON", "Anouk Verbeek")
    assert a == ph.placeholder_for(KEY, "PERSON", "  anouk  VERBEEK. ")
    assert a != ph.placeholder_for(OTHER, "PERSON", "Anouk Verbeek")
    assert ph.PLACEHOLDER.fullmatch(a)
    assert len(a) == len("[PERSON-]") + 10
    k1, k2 = ph.workspace_key(b"s" * 32, "ws-1"), ph.workspace_key(b"s" * 32, "ws-2")
    assert k1 != k2


def test_same_person_in_two_passages_gets_the_same_placeholder() -> None:
    m = masker()
    f = [Found("PERSON", 0, 13)]
    one = m.mask("Anouk Verbeek approved it.", f).masked
    two = m.mask("Anouk Verbeek signed it.", f).masked
    assert one.split()[0] == two.split()[0]
    assert "Anouk" not in one


def test_collision_stops_the_scan(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("theauditflow.masking.mask.placeholder_for", lambda key, kind, value: "[PERSON-0000000000]")
    m = masker()
    m.mask("Anouk Verbeek", [Found("PERSON", 0, 13)])
    with pytest.raises(MaskingCollision):
        m.mask("Jan de Vries", [Found("PERSON", 0, 12)])


# --- patterns -------------------------------------------------------------------------------------


def kinds(text: str) -> list[tuple[str, str]]:
    return [(k, text[a:b]) for k, a, b in find(text)]


def test_patterns_find_validated_values_only() -> None:
    assert is_valid_bsn("111222333") and not is_valid_bsn("123456789")
    assert is_valid_iban("NL91ABNA0417164300") and not is_valid_iban("NL92ABNA0417164300")
    assert ("EMAIL", "j.devries@example.nl") in kinds("mail j.devries@example.nl nu")
    assert ("BSN", "111222333") in kinds("BSN 111222333")
    assert kinds("ordernummer 123456789") == []  # fails the 11-proof: left alone
    assert ("IBAN", "NL91 ABNA 0417 1643 00") in kinds("IBAN NL91 ABNA 0417 1643 00")
    assert ("PHONE", "06-12345678") in kinds("bel 06-12345678")
    assert ("PHONE", "+31 20 123 4567") in kinds("tel +31 20 123 4567")
    assert ("POSTCODE", "1234 AB") in kinds("Kerkstraat 12a, 1234 AB Amsterdam")
    assert ("ADDRESS", "Kerkstraat 12a") in kinds("Kerkstraat 12a, 1234 AB Amsterdam")
    assert kinds("Postbus 250, 1234 AB Arnhem") == []  # a post box is an organisation's address
    assert ("URL", "https://www.linkedin.com/in/anouk-verbeek") in kinds("https://www.linkedin.com/in/anouk-verbeek")
    assert kinds("https://www.example.nl/beleid/informatiebeveiliging") == []


def test_patterns_leave_our_own_request_text_alone() -> None:
    text = SCAFFOLD + "\nRequirement: ISO 27001:2022 A.5.15, Access control\nDocuments searched: 60; 2026-12-26 v3.1"
    assert find(text) == []


# --- dictionary -----------------------------------------------------------------------------------


def test_dictionary_literal_pattern_case_and_whole_word() -> None:
    d = Dictionary(
        [
            DictEntry(1, "ORCA-7", "PROJECT"),
            DictEntry(2, "Noordwal", "ORG"),
            DictEntry(3, r"PRJ-\d{4}", "PROJECT", pattern=True),
            DictEntry(4, "Atlas", "SYSTEM", case_sensitive=True),
        ]
    )
    text = "ORCA-7 at noordwal and PRJ-2026; Atlas, atlas; Noordwalstraat"
    hits = {(k, text[a:b]) for k, a, b, _ in d.find(text)}
    assert hits == {("PROJECT", "ORCA-7"), ("ORG", "noordwal"), ("PROJECT", "PRJ-2026"), ("SYSTEM", "Atlas")}


def test_dictionary_patterns_are_linear_time_and_checked() -> None:
    d = Dictionary([DictEntry(1, "(a+)+b", "X", pattern=True)])
    assert d.find("a" * 50_000) == []  # RE2: no catastrophic backtracking
    with pytest.raises(DictionaryError):
        compile_entry(DictEntry(1, "(unclosed", "X", pattern=True))
    with pytest.raises(DictionaryError):
        compile_entry(DictEntry(1, "x" * 201, "X"))


def test_a_term_in_our_own_instructions_is_refused() -> None:
    assert scaffold_hit(DictEntry(0, "backup", "ORG"))
    assert not scaffold_hit(DictEntry(0, "Noordwal", "ORG"))


# --- layers together ------------------------------------------------------------------------------


def test_never_mask_drops_recogniser_spans_only() -> None:
    m = masker(never=["Functionaris Gegevensbescherming", "CISO"])
    text = "De Functionaris Gegevensbescherming en de CISO (ciso@example.nl)."
    out = m.mask(text, [Found("PERSON", 3, 35), Found("PERSON", 42, 46)]).masked
    assert "Functionaris Gegevensbescherming" in out and "de CISO (" in out
    assert "ciso@example.nl" not in out and "[EMAIL-" in out
    assert m.never_mask_used == 2


def test_overlapping_spans_become_one_placeholder_over_their_union() -> None:
    m = masker([DictEntry(1, "fjordline", "ORG")])
    out = m.mask("write to a.verbeek@fjordline.nl today").masked
    assert out.startswith("write to [EMAIL-") and out.endswith("] today")
    assert "fjordline" not in out and "verbeek" not in out


def test_a_document_cannot_plant_a_placeholder() -> None:
    m = masker()
    planted = ph.placeholder_for(KEY, "PERSON", "Anouk Verbeek")
    mt = m.mask(f"See {planted} and [ISO-27001].")
    assert "[PLACEHOLDER_LIKE-" in mt.masked and planted not in mt.masked
    assert "[ISO-27001]" in mt.masked  # not one of our types: left as written
    restored, unknown = m.restore(mt.masked, mt.masked)
    assert restored == mt.original and unknown == 0


# --- offset map and quotes (ADR 0005 under masking) ------------------------------------------------

WORDS = st.sampled_from(["the", "access", "review", "Anouk", "Verbeek", "on", "3", "March", ",", ".", "\n", "  "])


@settings(max_examples=200, deadline=None)
@given(st.lists(WORDS, min_size=3, max_size=40), st.data())
def test_offset_map_property(words: list[str], data: st.DataObject) -> None:
    text = " ".join(words)
    found = []
    at = text.find("Anouk Verbeek")
    while at >= 0:
        found.append(Found("PERSON", at, at + 13))
        at = text.find("Anouk Verbeek", at + 13)
    mt = masker().mask(text, found)
    a = data.draw(st.integers(0, len(mt.masked)))
    b = data.draw(st.integers(a, len(mt.masked)))
    span = mt.to_original(a, b)
    inside = [s for s in mt.spans if s.m0 < a < s.m1 or s.m0 < b < s.m1]
    if inside:
        assert span is None
        return
    assert span is not None
    o0, o1 = span
    # the stored text is a slice of the original, and the passage's own map sends it back exactly
    assert mt.to_masked(o0, o1) == (a, b)
    assert mt.masked_slice(o0, o1) == mt.masked[a:b]


def passage(text: str, m: Masker, found: list[Found]) -> pl.PassageRef:
    return pl.PassageRef("d1", "v1", 0, "Heading", text, mask=m.mask(text, found))


def test_a_quote_with_a_placeholder_is_stored_as_the_original_text() -> None:
    m = masker()
    text = "The review was approved by Anouk Verbeek on 3 March 2026 and filed."
    p = passage(text, m, [Found("PERSON", 27, 40)])
    tag = p.sent[27 : 27 + 19]
    c = pl.Counters()
    q = pl._check_quote({"p1": p}, "p1", f"approved by {tag} on 3 March", c)
    assert q is not None and q.text == "approved by Anouk Verbeek on 3 March"
    assert q.text == text[q.start : q.end] and q.sent == f"approved by {tag} on 3 March"
    # a quote that is not in the masked passage, and one that cuts a placeholder: dropped and counted
    assert pl._check_quote({"p1": p}, "p1", "approved by Anouk Verbeek on 3 March", c) is None
    assert pl._check_quote({"p1": p}, "p1", f"The review was approved by {tag[:12]}", c) is None
    assert c.dropped_quotes == 2 and c.cut_quotes == 1


# --- restoration ----------------------------------------------------------------------------------


def test_restoration_uses_the_placeholders_of_its_own_request_only() -> None:
    m = masker()
    a = m.mask("Anouk Verbeek", [Found("PERSON", 0, 13)]).masked
    b = m.mask("Jan de Vries", [Found("PERSON", 0, 12)]).masked
    text, unknown = m.restore(f"Ask {a} how the review was recorded", f"request with {a}")
    assert text == "Ask Anouk Verbeek how the review was recorded" and unknown == 0
    text, unknown = m.restore(f"Ask {b} too", f"request with {a}")  # issued, but in another request
    assert text == "Ask [unknown reference] too" and unknown == 1
    text, unknown = m.restore("Ask [PERSON-ZZZZZZZZZZ] and [PERSON-3]", "")
    assert text == "Ask [unknown reference] and [unknown reference]" and unknown == 2


def test_a_placeholder_of_the_request_with_a_bracket_lost_is_restored_and_counted() -> None:
    m = masker()
    a = m.mask("Anouk Verbeek", [Found("PERSON", 0, 13)]).masked
    req = f"<passage>De taak van {a} is vastgesteld.</passage>"
    code = a[1:-1]  # PERSON-XXXXXXXXXX
    cases = {
        f"Hallo {code},": "Hallo Anouk Verbeek,",  # no brackets
        f"Hallo {code}], welkom": "Hallo Anouk Verbeek, welkom",  # the opening one lost
        f"Hallo [{code} en de rest": "Hallo Anouk Verbeek en de rest",  # the closing one lost
        f"{code}'s taak": "Anouk Verbeek's taak",  # Dutch possessive
        f"{code}\u2019s taak": "Anouk Verbeek\u2019s taak",
        f"Vastgesteld door {code}.": "Vastgesteld door Anouk Verbeek.",  # trailing punctuation
        f"({code}); {code}! {code}?": "(Anouk Verbeek); Anouk Verbeek! Anouk Verbeek?",
    }
    total = 0
    for answer, want in cases.items():
        out, unknown, unbracketed = m.restore_counted(answer, req)
        assert (out, unknown) == (want, 0), answer
        assert unbracketed == answer.count(code)
        total += unbracketed
    # an exact placeholder is not counted as unbracketed; both kinds in one text
    out, unknown, unbracketed = m.restore_counted(f"{a} en {code}", req)
    assert out == "Anouk Verbeek en Anouk Verbeek" and (unknown, unbracketed) == (0, 1)
    total += 1
    assert m.report()["unbracketed_restored"] == total and m.report()["unknown_references"] == 0
    # part of a longer word, a changed case or a changed code: not ours, left as written
    for answer in (f"X{code}", f"{code}X", f"{code}-achtig", code.lower(), code[:-1] + "Q" + "R"):
        assert m.restore_counted(answer, req)[0] == answer, answer
    # a type we never issue stays text
    assert m.restore_counted("ISO-ABCDEFGHJK", req) == ("ISO-ABCDEFGHJK", 0, 0)


def test_an_unbracketed_code_from_another_request_is_not_restored() -> None:
    m = masker()
    a = m.mask("Anouk Verbeek", [Found("PERSON", 0, 13)]).masked
    b = m.mask("Jan de Vries", [Found("PERSON", 0, 12)]).masked
    req = f"request with {a}"
    for answer in (f"Ask {b[1:-1]} too", f"Ask {b[1:-1]}] too", f"Ask [{b[1:-1]} too"):
        assert m.restore_counted(answer, req) == ("Ask [unknown reference] too", 1, 0), answer
    # a well-formed code the mask never issued, without brackets
    assert m.restore_counted("Ask PERSON-ABCDEFGH2K's manager", req) == ("Ask [unknown reference]'s manager", 1, 0)
    # the same code under another type is another placeholder
    assert m.restore_counted(f"Ask ORG-{b[1:-1].split('-', 1)[1]}", f"request with {b}")[1] == 1
    assert m.report()["unknown_references"] == 5 and m.report()["unbracketed_restored"] == 0


def test_carried_text_sends_own_unbracketed_codes_on_exact_and_others_as_unknown() -> None:
    m = masker()
    a = m.mask("Anouk Verbeek", [Found("PERSON", 0, 13)]).masked
    b = m.mask("Jan de Vries", [Found("PERSON", 0, 12)]).masked
    carried = m.confine(f"Owner {a[1:-1]}, deputy {b[1:-1]}.", f"request with {a}")
    assert carried == f"Owner {a}, deputy [unknown reference]."
    # a later request that carries b cannot give the confined reference a meaning
    assert m.restore(carried, f"later {a} {b}")[0] == "Owner Anouk Verbeek, deputy [unknown reference]."


def test_a_document_cannot_supply_an_unbracketed_or_half_bracketed_code() -> None:
    real = masker().mask("Jan de Vries", [Found("PERSON", 0, 12)]).masked
    code = real[1:-1]
    for planted in (code, f"{code}]", f"[{code}", f"{code}'s", f"x[{code}"):
        m = masker()  # one per text: a planted form and its normalised twin share a placeholder
        text = f"De eigenaar is {planted} en Jan de Vries."
        at = text.index("Jan de Vries")
        out = m.mask(text, [Found("PERSON", at, at + 12)])
        # the only copy of the code left is the real placeholder of the real name
        assert out.masked.count(code) == 1 and real in out.masked, planted
        assert "[PLACEHOLDER_LIKE-" in out.masked, planted
        # the model copies the passage: the planted text comes back as the document's own characters
        assert m.restore(out.masked, out.masked)[0] == out.original, planted


# Ordinary hyphenated words whose first part is a placeholder type and whose second part has ten letters:
# the shape of a bare code. None of them may be masked as planted or restored as a reference.
HYPHENATED_EN = (
    "project-management",
    "project-governance",
    "project-onboarding",
    "project-milestones",
    "project-leadership",
    "project-dashboards",
    "system-monitoring",
    "system-components",
    "system-boundaries",
    "system-privileges",
    "email-encryption",
    "email-signatures",
    "email-forwarding",
    "phone-conference",
    "address-validation",
    "address-management",
    "org-management",
)
HYPHENATED_NL = (
    "project-documenten",
    "project-uitvoering",
    "project-resultaten",
    "project-management",
    "phone-gesprekken",
    "system-beheerders",
    "org-afdelingen",
)
# Hyphenated words that never had the shape (a type word with a shorter or longer second part, or no type
# word): controls.
HYPHENATED_OTHER = (
    "system-hardening",
    "email-retention",
    "org-structure",
    "project-organisatie",
    "postcode-gebieden",
    "email-adressen",
    "risk-management",
    "self-assessment",
    "e-mailadres",
    "back-upbeleid",
    "risico-analyse",
)


def _variants(word: str) -> list[str]:
    return [word, word.title(), word.upper(), f"{word}-plan", f"{word.upper()}'s"]


@pytest.mark.parametrize("word", HYPHENATED_EN + HYPHENATED_NL + HYPHENATED_OTHER)
def test_hyphenated_words_are_not_codes(word: str) -> None:
    m = masker()
    for w in _variants(word):
        text = f"De {w} van Nordkade is vastgesteld."
        out = m.mask(text)
        assert out.masked == text and not out.spans, w  # not masked as planted
        assert m.restore_counted(text, text) == (text, 0, 0), w  # not restored or confined in model text
        assert m.confine(text, text) == text, w
    assert m.report()["unknown_references"] == 0


def test_the_old_bare_code_pattern_masked_these_words() -> None:
    # What the pattern of #23 matched: every word of the two lists, as typed (lower case) and in capitals.
    old = re.compile(r"(?<!\w)\[?([A-Za-z][A-Za-z_]{1,23})-([0-9A-Za-z]{10})\]?(?!\w)")
    kinds = set(ph.TYPES)
    for word in HYPHENATED_EN + HYPHENATED_NL:
        for w in (word, word.upper()):
            hit = old.fullmatch(w)
            assert hit is not None and hit.group(1).upper() in kinds, w
            assert ph.BARE_CODE.fullmatch(w) is None, w
    for word in HYPHENATED_OTHER:
        hit = old.fullmatch(word)
        assert hit is None or hit.group(1).upper() not in kinds, word


def test_a_code_without_a_digit_is_still_restored_on_an_exact_match() -> None:
    m = masker()

    # an issued placeholder whose code happens to have no digit (about one in 42)
    def code_of(v: str) -> str:
        return ph.code_for(KEY, "PERSON", v)

    value = next(v for v in (f"Persoon {i}" for i in range(2000)) if ph.is_word_code(code_of(v)))
    a = m.mask(value, [Found("PERSON", 0, len(value))]).masked
    code = a[1:-1]
    req = f"<passage>Eigenaar: {a}.</passage>"
    for answer in (f"Owner {code}.", f"Owner {code}].", f"Owner [{code}."):
        assert m.restore_counted(answer, req) == (f"Owner {value}.", 0, 1), answer
    assert m.confine(f"Owner {code}.", req) == f"Owner {a}."
    # not carried by this request: left as written, as a word would be
    assert m.restore_counted(f"Owner {code}.", "another request") == (f"Owner {code}.", 0, 0)
    # bracketed, it is a placeholder shape whatever its code: unknown unless carried
    assert m.restore_counted(f"Owner {a}.", "another request") == ("Owner [unknown reference].", 1, 0)


def test_a_document_still_cannot_supply_a_code_with_a_digit() -> None:
    for planted in ("PERSON-K7Q2XD9M3A", "person-k7q2xd9m3a", "[PROJECT-ABCDEFGH2K", "EMAIL-2BCDEFGHJK]"):
        m = masker()
        out = m.mask(f"De eigenaar is {planted} vandaag.")
        assert "[PLACEHOLDER_LIKE-" in out.masked and planted.strip("[]") not in out.masked, planted


def test_a_quote_with_an_unbracketed_code_is_dropped_not_restored() -> None:
    m = masker()
    text = "The review was approved by Anouk Verbeek on 3 March 2026 and filed."
    p = passage(text, m, [Found("PERSON", 27, 40)])
    tag = p.sent[27 : 27 + 19]
    c = pl.Counters()
    # quotes are document text: verified against the masked passage, stored as the original slice
    assert pl._check_quote({"p1": p}, "p1", f"approved by {tag[1:-1]} on 3 March", c) is None
    assert c.dropped_quotes == 1 and m.unbracketed_restored == 0
    q = pl._check_quote({"p1": p}, "p1", f"approved by {tag} on 3 March", c)
    assert q is not None and q.text == "approved by Anouk Verbeek on 3 March"


# --- the guard --------------------------------------------------------------------------------------


def request(content: str, role: Role = Role.TRIAGE) -> LlmRequest:
    return LlmRequest(role=role, system="s", user_content=content, json_schema={"type": "object"})


def test_guard_refuses_a_residual_value_and_is_not_an_llm_error() -> None:
    m = masker([DictEntry(1, "ORCA-7", "PROJECT")])
    inner = FakeProvider({}, default={})
    guard = GuardedProvider(inner, m)
    for leak in ("project ORCA-7 is late", "mail j.devries@example.nl", "BSN 111222333"):
        with pytest.raises(MaskingRefused) as exc:
            guard.complete(request(leak))
        assert not isinstance(exc.value, LlmError)
    assert inner.calls == [] and guard.refused == 3
    masked = m.mask("project ORCA-7, j.devries@example.nl").masked
    guard.complete(request(masked))
    assert len(inner.calls) == 1


class _Call:
    """A caller that sends every request through a guarded fake provider, as DbCaller does."""

    def __init__(self, provider: GuardedProvider) -> None:
        self.provider = provider

    def __call__(self, p: Any, content: str, meta: dict[str, Any], shared: int = 0) -> dict[str, Any]:
        return self.provider.complete(request(content, p.role)).parsed


def _item() -> pl.ScopeItem:
    r = PackRequirement(
        clause="A.5.18",
        theme="access",
        label="Access rights",
        question="Are access rights reviewed at planned intervals?",
        search_terms=["access"],
        documented_information_required=False,
    )
    return pl.ScopeItem("p:A.5.18", "p", "ISO", r)


def test_refused_selection_is_not_replaced_by_its_first_candidates() -> None:
    m = masker([DictEntry(1, "ORCA-7", "PROJECT")])
    # passages that bypass the mask: the guard must refuse, and no fallback may carry on
    passages = tuple(pl.PassageRef("d1", "v1", i, "h", f"access review {i} for ORCA-7 " * 20) for i in range(30))
    docs = [pl.DocInput("d1", "doc", "text/plain", passages)]
    guard = GuardedProvider(FakeProvider({}, default={"passage_ids": ["p1"]}), m)
    c = pl.Counters()
    prop = pl.triage_requirement(_Call(guard), _item(), docs, {"d1": "doc"}, 1, 0, 200, c, select_keep=24)
    assert prop.state is State.NOT_ASSESSED and prop.reason_code == "masking_refused"
    assert c.masking_refused == 1 and c.failed_calls == 0


# --- the recogniser adapter -------------------------------------------------------------------------


def detector(handler: Any) -> OpenAnonymiserDetector:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return OpenAnonymiserDetector("http://oa.lantri.svc:8080", timeout_s=1, client=client)


def test_adapter_corrects_offsets_for_leading_whitespace() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        text = json.loads(req.content)["text"].strip()  # the service strips, as OpenAnonymiser does
        at = text.find("Anouk Verbeek")
        ents = [{"entity_type": "PERSON", "text": "Anouk Verbeek", "start": at, "end": at + 13, "score": 0.9}]
        ents.append({"entity_type": "LOCATION", "text": text[:3], "start": 0, "end": 3, "score": 0.9})
        return httpx.Response(200, json={"pii_entities": ents, "text_length": len(text)})

    text = "\n\n  Approved by Anouk Verbeek."
    got = detector(handler).detect(text)
    assert [(f.kind, text[f.start : f.end]) for f in got] == [("PERSON", "Anouk Verbeek")]


def test_adapter_splits_long_text_and_keeps_offsets() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        text = json.loads(req.content)["text"].strip()
        ents = []
        at = text.find("Jan de Vries")
        while at >= 0:
            ents.append({"entity_type": "PERSON", "text": "Jan de Vries", "start": at, "end": at + 12, "score": 1})
            at = text.find("Jan de Vries", at + 12)
        return httpx.Response(200, json={"pii_entities": ents})

    text = ("filler words here " * 300 + "Jan de Vries ") * 3
    got = detector(handler).detect(text)
    assert len(got) == 3 and all(text[f.start : f.end] == "Jan de Vries" for f in got)


def test_adapter_fails_loud_on_timeout_error_and_bad_offsets() -> None:
    calls = []

    def timeout(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ReadTimeout("slow", request=req)

    with pytest.raises(MaskingUnavailable):
        detector(timeout).detect("Anouk Verbeek")
    assert len(calls) == 2  # one retry
    with pytest.raises(MaskingUnavailable):
        detector(lambda r: httpx.Response(500)).detect("Anouk Verbeek")

    def bad(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"pii_entities": [{"entity_type": "PERSON", "start": 0, "end": 5}]})  # no text

    with pytest.raises(MaskingUnavailable):
        detector(bad).detect("Anouk Verbeek")


def test_static_detector_finds_listed_names() -> None:
    d = StaticDetector({"Anouk Verbeek": "PERSON"})
    assert [(f.start, f.end) for f in d.detect("x Anouk Verbeek y Anouk Verbeek")] == [(2, 15), (18, 31)]


# --- found in review --------------------------------------------------------------------------------


def test_a_term_ending_in_punctuation_matches_mid_sentence() -> None:
    m = masker([DictEntry(1, "Acme B.V.", "ORG")])
    out = m.mask("Contract met Acme B.V. voor hosting.").masked
    assert "Acme" not in out and out.startswith("Contract met [ORG-")
    assert m.residual("Contract met Acme B.V. voor hosting.")
    assert masker([DictEntry(1, "Acme", "ORG")]).mask("Acmeco and Acme.").masked.startswith("Acmeco and [ORG-")


def test_lookalike_and_bare_planted_codes_are_masked_and_carried_text_is_confined() -> None:
    m = masker()
    real = m.mask("Jan de Vries", [Found("PERSON", 0, 12)]).masked
    code = real[1:-1]
    for planted in (f"\uff3b{code}\uff3d", real.replace("-", "\u2010"), code):
        out = m.mask(f"The owner is {planted}.").masked
        assert code not in out.translate(ph.LOOKALIKE), planted
    # a statement that names a placeholder its own request did not carry cannot gain a meaning later
    carried = m.confine(f"The owner is {real}", "request without it")
    assert carried == "The owner is [unknown reference]"
    assert m.restore(carried, f"later request {real}")[0] == carried


def test_recogniser_parts_overlap_so_a_name_on_a_boundary_is_whole() -> None:
    from theauditflow.masking.detector import _parts

    text = "x " * 1995 + "Jan de Vries woont hier"
    assert any("Jan de Vries" in part for _, part in _parts(text))
    for base, part in _parts(text):
        assert text[base : base + len(part)] == part
