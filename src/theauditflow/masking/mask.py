"""The masker (ADR 0014): spans from three layers, merged into placeholders, with an offset map back to
the original text; the residual check of the provider-port guard; restoration of model text.

Layers, in order: text that already looks like one of our placeholders (`PLACEHOLDER_LIKE`, so a document
cannot plant one), the workspace dictionary, the validated patterns, the recogniser. The never-mask list
drops a recogniser span whose whole text is on the list; it never removes a dictionary or pattern span.
Overlapping spans are masked as one placeholder over their union, typed by the longest span (an earlier
layer on a tie): a partial overlap must not leave half an identifier in the text.
"""

from __future__ import annotations

import bisect
import re
import threading
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from theauditflow.masking import patterns
from theauditflow.masking.detector import Found
from theauditflow.masking.dictionary import Dictionary
from theauditflow.masking.never_defaults import TERMS as DEFAULT_NEVER
from theauditflow.masking.never_defaults import strip_article
from theauditflow.masking.placeholders import (
    BARE_CODE,
    LOOKALIKE,
    PLACEHOLDER,
    PLACEHOLDER_LIKE,
    PLACEHOLDER_SHAPE,
    TYPES,
    UNBRACKETED,
    UNKNOWN_REFERENCE,
    is_word_code,
    normalised,
    placeholder_for,
)

LAYERS = ("placeholder_like", "dictionary", "patterns", "recogniser")
_NUMBER = re.compile(r"\d[\d.,]*\s+")
_EDGE = " \t\r\n.,;:!?\"'()[]{}<>"
# What restoration looks at in model text: any bracketed placeholder shape first, then one of ours with a
# bracket lost.
_MODEL_REFERENCE = re.compile(f"{PLACEHOLDER_SHAPE.pattern}|{UNBRACKETED.pattern}")


class MaskingCollision(Exception):
    """Two different values got the same code in one scan; the scan stops before any model call."""


@dataclass(frozen=True)
class Span:
    o0: int  # original start
    o1: int  # original end (exclusive)
    m0: int  # masked start
    m1: int  # masked end (exclusive)
    placeholder: str
    kind: str
    layer: str
    entries: tuple[int, ...] = ()


@dataclass(frozen=True)
class MaskedText:
    original: str
    masked: str
    spans: tuple[Span, ...] = ()
    _m1s: tuple[int, ...] = field(default=(), compare=False, repr=False)
    _o1s: tuple[int, ...] = field(default=(), compare=False, repr=False)

    @staticmethod
    def build(original: str, masked: str, spans: Sequence[Span]) -> MaskedText:
        return MaskedText(original, masked, tuple(spans), tuple(s.m1 for s in spans), tuple(s.o1 for s in spans))

    def _inside_m(self, p: int) -> bool:
        i = bisect.bisect_right(self._m1s, p)
        return i < len(self.spans) and self.spans[i].m0 < p < self.spans[i].m1

    def _orig(self, p: int) -> int:
        i = bisect.bisect_right(self._m1s, p) - 1
        if i < 0:
            return p
        s = self.spans[i]
        return s.o1 + (p - s.m1)

    def to_original(self, m0: int, m1: int) -> tuple[int, int] | None:
        """Original offsets for a masked range; None when either end falls inside a placeholder."""
        if self._inside_m(m0) or self._inside_m(m1):
            return None
        return self._orig(m0), self._orig(m1)

    def to_masked(self, o0: int, o1: int) -> tuple[int, int]:
        """Masked offsets for an original range, widened to whole placeholders."""

        def at(p: int, start: bool) -> int:
            for s in self.spans:
                if s.o0 < p < s.o1:
                    return s.m0 if start else s.m1
            i = bisect.bisect_right(self._o1s, p) - 1
            if i < 0:
                return p
            s = self.spans[i]
            return s.m1 + (p - s.o1)

        return at(o0, True), at(o1, False)

    def masked_slice(self, o0: int, o1: int) -> str:
        a, b = self.to_masked(o0, o1)
        return self.masked[a:b]


def unmasked(text: str) -> MaskedText:
    return MaskedText.build(text, text, ())


@dataclass(frozen=True)
class _Raw:
    start: int
    end: int
    kind: str
    rank: int
    entry: int | None = None


class Masker:
    """One per scan. Holds the reverse map (placeholder -> first surface form) in memory only."""

    def __init__(
        self,
        key: bytes,
        dictionary: Dictionary | None = None,
        never_mask: Iterable[str] = (),
        detector_version: str = "",
        defaults: bool = True,
    ) -> None:
        self.key = key
        self.defaults = defaults  # the built-in never-mask list (never_defaults.py)
        self.dictionary = dictionary or Dictionary([])
        self.never = {normalised(t) for t in never_mask if t.strip()}
        self.detector_version = detector_version
        self.surface: dict[str, str] = {}
        self._value: dict[str, str] = {}
        self.kinds = set(TYPES) | {e.kind for e in self.dictionary.entries} | {PLACEHOLDER_LIKE}
        self.lock = threading.Lock()
        # Report counters: no values.
        self.by_type: Counter[str] = Counter()
        self.by_entry: Counter[int] = Counter()
        self.by_document: Counter[str] = Counter()
        self.by_layer: Counter[str] = Counter()
        self.never_mask_used = 0
        self.unknown_references = 0
        self.unbracketed_restored = 0  # this request's own placeholders, back with a bracket lost

    def _planted(self, text: str) -> list[_Raw]:
        t = text.translate(LOOKALIKE)  # same length: offsets stay valid
        out = [_Raw(m.start(), m.end(), PLACEHOLDER_LIKE, 0) for m in PLACEHOLDER.finditer(t)]
        for m in PLACEHOLDER_SHAPE.finditer(t):
            if m.group(0)[1:].split("-", 1)[0].upper() in self.kinds:
                out.append(_Raw(m.start(), m.end(), PLACEHOLDER_LIKE, 0))
        for m in BARE_CODE.finditer(t):
            if m.group(1).upper() in self.kinds:
                out.append(_Raw(m.start(), m.end(), PLACEHOLDER_LIKE, 0))
        return out

    def raw_spans(self, text: str, found: Sequence[Found] = ()) -> list[_Raw]:
        raw = self._planted(text)
        raw += [_Raw(a, b, k, 1, e) for k, a, b, e in self.dictionary.find(text)]
        raw += [_Raw(a, b, k, 2) for k, a, b in patterns.find(text)]
        for f in found:
            a, b = f.start, f.end
            # whole words: a recogniser span that starts or ends inside a word is widened to the word, so
            # no part of a name stays readable next to its placeholder
            while a > 0 and text[a - 1].isalnum() and a < len(text) and text[a].isalnum():
                a -= 1
            while b < len(text) and b > 0 and text[b - 1].isalnum() and text[b].isalnum():
                b += 1
            while a < b and text[a] in _EDGE:
                a += 1
            while b > a and text[b - 1] in _EDGE:
                b -= 1
            # leading or trailing numbers ("40 staff") are not part of a name
            while f.kind == "PERSON" and a < b and _NUMBER.match(text, a):
                a = _NUMBER.match(text, a).end()  # type: ignore[union-attr]
            if b <= a:
                continue
            n = normalised(text[a:b])
            if n in self.never or (self.defaults and strip_article(n) in DEFAULT_NEVER):
                self.never_mask_used += 1
                continue
            raw.append(_Raw(a, b, f.kind, 3))
        return raw

    def mask(
        self, text: str, found: Sequence[Found] = (), document: str | None = None, count: bool = True
    ) -> MaskedText:
        raw = sorted(self.raw_spans(text, found), key=lambda r: (r.start, -r.end))
        clusters: list[list[_Raw]] = []
        end = -1
        for r in raw:
            if clusters and r.start < end:
                clusters[-1].append(r)
                end = max(end, r.end)
            else:
                clusters.append([r])
                end = r.end
        pieces: list[str] = []
        spans: list[Span] = []
        at = 0
        mlen = 0
        for c in clusters:
            o0, o1 = min(r.start for r in c), max(r.end for r in c)
            rep = min(c, key=lambda r: (-(r.end - r.start), r.rank))
            kind = PLACEHOLDER_LIKE if any(r.rank == 0 for r in c) else rep.kind
            value = text[o0:o1]
            ph = placeholder_for(self.key, kind, value)
            with self.lock:
                seen = self._value.setdefault(ph, normalised(value))
                if seen != normalised(value):
                    raise MaskingCollision("two values share one placeholder code")
                self.surface.setdefault(ph, value)
            pieces.append(text[at:o0])
            mlen += o0 - at
            spans.append(
                Span(o0, o1, mlen, mlen + len(ph), ph, kind, LAYERS[rep.rank], tuple(r.entry for r in c if r.entry))
            )
            pieces.append(ph)
            mlen += len(ph)
            at = o1
            if not count:
                continue
            self.by_type[kind] += 1
            self.by_layer[LAYERS[rep.rank]] += 1
            for e in {r.entry for r in c if r.entry is not None}:
                self.by_entry[e] += 1
            if document is not None:
                self.by_document[document] += 1
        pieces.append(text[at:])
        return MaskedText.build(text, "".join(pieces), spans)

    def residual(self, text: str) -> list[tuple[str, str]]:
        """Layers 1 and 2 over text with our placeholders blanked: (layer, type) of each value still there."""
        blank = PLACEHOLDER.sub(" ", text)
        hits = [("dictionary", k) for k, _a, _b, _e in self.dictionary.find(blank)]
        hits += [("patterns", k) for k, _a, _b in patterns.find(blank)]
        return hits

    def _reference(self, m: re.Match[str], request: str) -> tuple[str, str | None]:
        """What a `_MODEL_REFERENCE` match in model text is: ("other", None) when not of a known type, or
        when unbracketed without a digit in the code (a hyphenated word), left as written; ("own",
        placeholder) when it is exactly a placeholder this request carried, bracketed or with a bracket
        lost; ("unknown", None) for any other code of a known type."""
        s = m.group(0)
        if m.group("code") is None:  # bracketed: any placeholder shape
            if s[1:].split("-", 1)[0].upper() not in self.kinds:
                return "other", None
            full = s
        else:
            if m.group("type") not in self.kinds:
                return "other", None
            full = f"[{m.group('type')}-{m.group('code')}]"
        if full in self.surface and full in request:
            return "own", full
        if m.group("code") is not None and is_word_code(m.group("code")):
            return "other", None  # a hyphenated word in capitals (PROJECT-MANAGEMENT), not a code
        return "unknown", None

    def confine(self, text: str, request: str) -> str:
        """Model text kept to send on (a claim's statement, a rationale): every placeholder-shaped string
        of a known type that the producing request did not carry becomes "[unknown reference]", so a
        later request cannot give it a meaning (T22). Unbracketed codes are treated the same way, because
        restoration decodes them; one of the request's own is sent on in its exact bracketed form."""

        def repl(m: re.Match[str]) -> str:
            what, full = self._reference(m, request)
            return m.group(0) if what == "other" else full or UNKNOWN_REFERENCE

        return _MODEL_REFERENCE.sub(repl, text.translate(LOOKALIKE))

    def restore(self, text: str, request: str) -> tuple[str, int]:
        """Placeholders of this request back to their values; any other placeholder-shaped string of a
        known type becomes "[unknown reference]". Returns the text and how many were unknown."""
        out, unknown, _unbracketed = self.restore_counted(text, request)
        return out, unknown

    def restore_counted(self, text: str, request: str) -> tuple[str, int, int]:
        """`restore`, also returning how many of the request's placeholders came back with a bracket lost.

        Such a placeholder (`PERSON-K7Q2XD9M3A`, `PERSON-K7Q2XD9M3A]`, `[PERSON-K7Q2XD9M3A`) is restored
        only when it is exactly the type and code of a placeholder this request carried: the same keyed
        code, so no value is guessed. A code of a known type that the request did not carry becomes
        "[unknown reference]", bracketed or not. Both are counted in the report."""
        unknown = 0
        unbracketed = 0

        def repl(m: re.Match[str]) -> str:
            nonlocal unknown, unbracketed
            what, full = self._reference(m, request)
            if what == "other":
                return m.group(0)
            if full is None:
                unknown += 1
                return UNKNOWN_REFERENCE
            unbracketed += m.group("code") is not None
            return self.surface[full]

        out = _MODEL_REFERENCE.sub(repl, text)
        if unknown or unbracketed:
            with self.lock:
                self.unknown_references += unknown
                self.unbracketed_restored += unbracketed
        return out, unknown, unbracketed

    def report(self) -> dict[str, object]:
        return {
            "by_type": dict(sorted(self.by_type.items())),
            "by_layer": dict(sorted(self.by_layer.items())),
            "by_entry": {str(k): v for k, v in sorted(self.by_entry.items())},
            "by_document": dict(sorted(self.by_document.items())),
            "never_mask_used": self.never_mask_used,
            "unknown_references": self.unknown_references,
            "unbracketed_restored": self.unbracketed_restored,
            "placeholders": len(self.surface),
        }
