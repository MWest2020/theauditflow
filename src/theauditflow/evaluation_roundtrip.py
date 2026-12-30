"""Masking round trip with a real model (ADR 0014, evaluation of 29 December 2026): what leaves the host, what
the model sends back, and whether restoring the placeholders gives the original values in quotes, model text
and the report.

The synthetic Noordwal Demo B.V. set gets planted direct identifiers (`plant_demo`): synthetic person names,
e-mail addresses, phone numbers and IBANs from the generators of `evaluation_masking`, written into the
documents' own sections, with the values recorded. The functions here count; they never print a value.
The live run is `tests/test_masking_roundtrip_live.py`; the result is in
`docs/reference/eval-2026-12-29-masking-roundtrip.md`.
"""

from __future__ import annotations

import random
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from theauditflow.evaluation_masking import value_of
from theauditflow.masking.mask import Masker
from theauditflow.masking.placeholders import PLACEHOLDER, UNKNOWN_REFERENCE

KINDS = ("PERSON", "EMAIL", "PHONE", "IBAN")
# Sentences in the documents' language, one or two per section. {P}, {Q}: two people; {E}, {T}, {I}: e-mail,
# phone and IBAN.
SENTENCES = (
    "Eigenaar van dit onderdeel is {P} ({E}).",
    "Vragen hierover gaan naar {P}, telefoon {T}.",
    "Vastgesteld door {P} na overleg met {Q}.",
    "Betalingen aan de leverancier gaan naar rekening {I}, ten name van {P}.",
    "Bij afwezigheid neemt {Q} de taak van {P} over; bereikbaar op {T} of via {E}.",
    "De melding van {P} is op 4 februari besproken met {Q}.",
)


@dataclass(frozen=True)
class PlantedValue:
    document: str
    kind: str
    value: str


def _person(rng: random.Random, one_line: bool) -> str:
    v = value_of("PERSON", rng)
    return " ".join(v.split()) if one_line else v


def plant_demo(text_dir: Path, out_dir: Path, seed: int = 29) -> list[PlantedValue]:
    """Copies the demo set's text forms to `out_dir` with identifiers planted after the first paragraph of
    each section (Markdown) or at the end (tables). A small pool of people recurs across documents, so the
    same person must get the same placeholder everywhere."""
    rng = random.Random(seed)  # noqa: S311 - synthetic test data, not a secret
    people = [_person(rng, one_line=i % 3 != 0) for i in range(14)]
    out_dir.mkdir(parents=True, exist_ok=True)
    gold: list[PlantedValue] = []

    def sentence(doc: str, one_line: bool) -> str:
        tpl = rng.choice(SENTENCES)
        p, q = rng.sample(people, 2)
        if one_line:
            p, q = " ".join(p.split()), " ".join(q.split())
        fill = {"P": p, "Q": q, "E": value_of("EMAIL", rng), "T": value_of("PHONE", rng), "I": value_of("IBAN", rng)}
        for key, kind in (("P", "PERSON"), ("Q", "PERSON"), ("E", "EMAIL"), ("T", "PHONE"), ("I", "IBAN")):
            if "{" + key + "}" in tpl:
                gold.append(PlantedValue(doc, kind, fill[key]))
        return tpl.format(**fill)

    for path in sorted(text_dir.iterdir()):
        if path.suffix not in (".md", ".txt"):
            continue
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".md":
            parts = re.split(r"(?m)^(?=## )", text)
            out = []
            for part in parts:
                paras = part.split("\n\n")
                at = 2 if part.startswith("## ") and len(paras) > 2 else 1
                paras.insert(min(at, len(paras)), sentence(path.name, one_line=False))
                out.append("\n\n".join(paras))
            text = "".join(out)
        else:
            text = text.rstrip("\n") + "\n\n" + " ".join(sentence(path.name, True) for _ in range(2)) + "\n"
        (out_dir / path.name).write_text(text, encoding="utf-8")
    return gold


def _norm(s: str) -> str:
    return " ".join(s.split()).casefold()


def payload_leaks(gold: Sequence[PlantedValue], payloads: Sequence[str]) -> dict[str, dict[str, int]]:
    """Per type: distinct values, values found whole in any payload, and (persons) values of which a name
    part of four or more letters is found as a whole word."""
    text = "\n".join(_norm(p) for p in payloads)
    out: dict[str, dict[str, int]] = {}
    for kind in KINDS:
        values = sorted({g.value for g in gold if g.kind == kind})
        whole = sum(1 for v in values if _norm(v) in text)
        part = 0
        if kind == "PERSON":
            for v in values:
                names = [w for w in re.findall(r"[^\W\d_]{4,}", v) if w.casefold() not in ("van", "der", "den")]
                if any(re.search(rf"(?<!\w){re.escape(w.casefold())}(?!\w)", text) for w in names):
                    part += 1
        out[kind] = {"values": len(values), "whole": whole, "name_part": part}
    return out


def strings_of(obj: Any) -> Iterable[str]:
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from strings_of(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings_of(v)


def issued_codes(request: str) -> set[str]:
    return {m.group(2) for m in PLACEHOLDER.finditer(request)}


def answer_forms(answer: str, request: str, masker: Masker) -> Counter[str]:
    """How the placeholders of `request` come back in one model text:

    - intact: an exact placeholder of this request (restored to its value);
    - unbracketed: a placeholder of this request with one or both brackets lost, type and code exact
      (restored to its value, counted separately; the first runs of 29 December left it as is);
    - flagged: a code of a known type that is not one of this request's, bracketed or not (restored as
      "[unknown reference]", counted); without brackets only when its code holds a digit, since
      30 December (otherwise it is a hyphenated word, left as written);
    - unflagged: a code of this request that is still there after restoring, because the model changed its
      form beyond what restoration accepts (a translated type, a changed code): shown as is, not decoded;
    - dropped: a placeholder of the request that the model text does not use (paraphrased; not an error).
    """
    c: Counter[str] = Counter()
    sent = {m.group(0) for m in PLACEHOLDER.finditer(request)}
    c["intact"] += sum(1 for m in PLACEHOLDER.finditer(answer) if m.group(0) in sent and m.group(0) in masker.surface)
    restored, unknown, unbracketed = masker.restore_counted(answer, request)
    c["unbracketed"] += unbracketed
    c["flagged"] += unknown
    low = restored.casefold()
    c["unflagged"] += sum(low.count(code.casefold()) for code in issued_codes(request))
    c["dropped"] += sum(1 for s in sent if s not in answer and s[1:-1] not in answer)
    return c


def unflagged_shapes(restored: str, codes: set[str]) -> Counter[str]:
    """The form of each code still in restored text, without its value: "PERSON-CODE" (no brackets),
    "[PERSOON-CODE]" (type changed), "CODE" (code alone)."""
    out: Counter[str] = Counter()
    for code in codes:
        for m in re.finditer(re.escape(code), restored, re.IGNORECASE):
            before = re.search(r"(\[)?(?:([^\W\d_][^\W\d]{1,23})-)?$", restored[max(0, m.start() - 26) : m.start()])
            b, kind = (before.group(1), before.group(2)) if before else (None, None)
            after = restored[m.end() : m.end() + 1] == "]"
            out[f"{'[' if b else ''}{kind + '-' if kind else ''}CODE{']' if after else ''}"] += 1
    return out


def residue(texts: Iterable[str], codes: set[str]) -> dict[str, int]:
    """Placeholders, issued codes and unknown references left in stored or shown text."""
    out = {"placeholders": 0, "codes": 0, "unknown_references": 0}
    for t in texts:
        out["placeholders"] += len(PLACEHOLDER.findall(t))
        out["unknown_references"] += t.count(UNKNOWN_REFERENCE)
        low = t.casefold()
        out["codes"] += sum(low.count(c.casefold()) for c in codes)
    return out


# The stress probe: free-text tasks on masked passages, with no word in the prompt about placeholders, that
# invite a model to change them (translate, inflect, split a name).
PROBE_TASKS = {
    "translate": "Summarise the passage in two or three English sentences. Say who is responsible for what "
    "and how they can be reached.",
    "inflect": "Herschrijf de passage in lopend Nederlands. Gebruik de bezitsvorm voor wie iets doet (zoals "
    "'de taak van ...' of '...'s taak') en noem iedere persoon die erin voorkomt.",
    "greet": "Write a short e-mail about this passage to the people it names. Greet each of them by first "
    "name and give their contact details at the end.",
}
PROBE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["text"],
    "properties": {"text": {"type": "string", "maxLength": 2000}},
}
