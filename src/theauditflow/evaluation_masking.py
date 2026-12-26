"""Masking evaluation (openspec/changes/add-pseudonymisation, group 1 and 5): planted direct identifiers in
the three lab companies' documents, span leaks per type and layer with a Wilson interval, payload leaks in
captured requests, over-masking. Prints no value.

The planter is deterministic for a seed. Names come from a source no detector list is built from: first
names and surnames combined here, with particles, initials, bare surnames, double surnames, odd casing
and a line break inside the value. BSNs pass the 11-proof, IBANs pass mod-97. One company is held out:
the never-mask list is tuned on the other two and frozen before it is measured.
"""

from __future__ import annotations

import itertools
import math
import random
import string
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from theauditflow.evaluation_recall import COMPANIES, lab_set
from theauditflow.masking.detector import Detector, Found
from theauditflow.masking.mask import Masker
from theauditflow.masking.patterns import find as pattern_find
from theauditflow.masking.patterns import is_valid_bsn, is_valid_iban

HELD_OUT = "manufacturer"
# The people the writer role already put in the lab documents (task 1.2), labelled once from the plans'
# profiles: a mask over one of these is a found name, not over-masking.
WRITER_NAMES = {
    "saas-40": ["Ruben Okafor", "Lotte Brand", "Sanne de Wit", "Joris Tan"],
    "municipality": ["Annelies Groen", "Marloes Veenstra", "Ahmed Bakker", "Pieter Smit", "Femke Dijkstra"],
    "manufacturer": ["Erik Brakel", "Henk Mulder", "Wim Hendriks", "Ilse Postma"],
}
TYPES = ("PERSON", "EMAIL", "PHONE", "IBAN", "BSN", "POSTCODE", "ADDRESS")

_FIRST = ["Anouk", "Bas", "Charlotte", "Dirk", "Eline", "Floor", "Gijs", "Hanna", "Iris", "Jeroen", "Karin", "Lars",
          "Maaike", "Niels", "Olga", "Pieter", "Quinten", "Roos", "Stijn", "Tamara", "Ugo", "Vera", "Wouter",
          "Xander", "Yara", "Zoë", "Mohammed", "Fatima", "Priya", "Chen", "Aleksandra", "Ömer", "Siobhan",
          "Tjeerd", "Hylke", "Rianne", "Bram", "Esmée", "Joost", "Liselotte"]  # fmt: skip
_LAST = ["Bakker", "Visser", "Smit", "Meijer", "Mulder", "Bos", "Vos", "Peters", "Hendriks", "Dekker", "Brouwer",
         "Dijkstra", "Kuipers", "Veenstra", "Postma", "Hoekstra", "Yilmaz", "El Amrani", "Nguyen", "Kowalski",
         "Okonkwo", "Haddou", "Sterk", "Wijnands", "Oosterhuis", "Lambrechts", "Terpstra", "Brinkman"]  # fmt: skip
_PARTICLE = ["van", "de", "van der", "van den", "de", "ter", "van 't"]
_STREETS = ["Kerkstraat", "Dorpsweg", "Stationslaan", "Molenplein", "Prinsengracht", "Havenkade", "Julianalaan",
            "Burgemeester Smitlaan", "Beukenhof", "Lindendreef"]  # fmt: skip
_CONTEXT = {
    "PERSON": ["Approved by {v} on 3 March.", "Owner: {v}.", "Contact person {v} confirmed this.",
               "Opgesteld door {v}.", "Akkoord: {v}, directie.", "{v} reported the incident."],
    "EMAIL": ["Questions go to {v}.", "Mail: {v}.", "Melden via {v}."],
    "PHONE": ["Call {v} out of hours.", "Telefoon: {v}.", "Bereikbaar op {v}."],
    "IBAN": ["Payments to {v}.", "Rekening {v} ten name van de leverancier."],
    "BSN": ["BSN of the employee: {v}.", "Burgerservicenummer {v}."],
    "POSTCODE": ["Postal address {v}.", "Adres: {v}."],
    "ADDRESS": ["Visiting address {v}.", "Bezoekadres {v}."],
}  # fmt: skip


def person(rng: random.Random) -> str:
    f, ln = rng.choice(_FIRST), rng.choice(_LAST)
    form = rng.randrange(8)
    if form == 0:
        return f"{f} {rng.choice(_PARTICLE)} {ln}"
    if form == 1:
        return f"{f[0]}. {ln}"
    if form == 2:
        return f"{f} {ln}-{rng.choice(_LAST)}"
    if form == 3:
        return f"{f} {ln}".upper()
    if form == 4:
        return f"{f}\n{ln}"
    if form == 5:
        return f"{f[0]}.{rng.choice('ABCDEFGHJKLMNPRSTW')}. {rng.choice(_PARTICLE)} {ln}"
    return f"{f} {ln}"


def bsn(rng: random.Random) -> str:
    while True:
        d = "".join(rng.choice(string.digits) for _ in range(9))
        if is_valid_bsn(d):
            return d


def iban(rng: random.Random) -> str:
    bank = rng.choice(["ABNA", "INGB", "RABO", "TRIO", "SNSB"])
    acct = "".join(rng.choice(string.digits) for _ in range(10))
    body = bank + acct + "NL00"
    num = int("".join(str(int(c, 36)) for c in body))
    check = 98 - num % 97
    value = f"NL{check:02d}{bank}{acct}"
    assert is_valid_iban(value)
    if rng.random() < 0.5:
        value = " ".join(value[i : i + 4] for i in range(0, len(value), 4))
    return value


def value_of(kind: str, rng: random.Random) -> str:
    if kind == "PERSON":
        return person(rng)
    if kind == "EMAIL":
        local = f"{rng.choice(_FIRST).lower()}.{rng.choice(_LAST).lower().replace(' ', '')}"
        return f"{local}@{rng.choice(['example.nl', 'voorbeeld.org', 'mail.example.com'])}"
    if kind == "PHONE":
        return rng.choice(
            [
                f"06-{rng.randrange(10**7, 10**8)}",
                f"+31 6 {rng.randrange(1000, 9999)} {rng.randrange(1000, 9999)}",
                f"020-{rng.randrange(10**6, 10**7)}",
                f"(030) {rng.randrange(100, 999)} {rng.randrange(10, 99)} {rng.randrange(10, 99)}",
            ]
        )
    if kind == "IBAN":
        return iban(rng)
    if kind == "BSN":
        return bsn(rng)
    if kind == "POSTCODE":
        letters = rng.choice("BCDGHJKLMNPRTVWXZ") + rng.choice("ABCEGHJKLMNPRTVWXZ")
        return f"{rng.randrange(1000, 9999)} {letters} {rng.randrange(1, 300)}"
    if kind == "ADDRESS":
        suffix = rng.choice(["", "a", "b", "-2"])
        return f"{rng.choice(_STREETS)} {rng.randrange(1, 400)}{suffix}"
    raise ValueError(kind)


@dataclass(frozen=True)
class Gold:
    company: str
    unit: int  # index of the planted text
    kind: str
    start: int
    end: int


@dataclass
class Planted:
    texts: list[str]
    company: list[str]
    gold: list[Gold]


def plant(seed: int = 1, per_type: int = 300, persons: int = 1000, per_text: int = 4) -> Planted:
    """Synthetic identifiers in the lab companies' passages, at recorded offsets."""
    rng = random.Random(seed)  # noqa: S311 - a seeded test set
    units = [(c, p.text) for c in COMPANIES for d in lab_set(c).docs for p in d.passages]
    want = [k for k in TYPES for _ in range(persons if k == "PERSON" else per_type)]
    rng.shuffle(want)
    out = Planted([], [], [])
    i = 0
    while want:
        company, base = units[i % len(units)]
        i += 1
        text = base
        gold: list[Gold] = []
        for _ in range(min(per_text, len(want))):
            kind = want.pop()
            v = value_of(kind, rng)
            sentence = rng.choice(_CONTEXT[kind])
            pre, post = sentence.split("{v}")
            # at a paragraph break or the end, so no planted value splits a word of the document
            breaks = [j for j in range(len(text)) if text.startswith("\n\n", j)] + [len(text)]
            at = rng.choice(breaks)
            insert = "\n\n" + pre
            start = at + len(insert)
            text = text[:at] + insert + v + post + text[at:]
            shift = len(insert) + len(v) + len(post)
            gold = [
                Gold(g.company, g.unit, g.kind, g.start + shift, g.end + shift) if g.start >= at else g for g in gold
            ]
            gold.append(Gold(company, len(out.texts), kind, start, start + len(v)))
        out.texts.append(text)
        out.company.append(company)
        out.gold.extend(gold)
    return out


def check(p: Planted) -> list[str]:
    """Spans in range, not overlapping, BSN and IBAN valid."""
    problems = []
    by_unit: dict[int, list[Gold]] = {}
    for g in p.gold:
        by_unit.setdefault(g.unit, []).append(g)
        t = p.texts[g.unit]
        if not 0 <= g.start < g.end <= len(t):
            problems.append(f"unit {g.unit}: span out of range")
            continue
        v = t[g.start : g.end]
        if g.kind == "BSN" and not is_valid_bsn(v):
            problems.append(f"unit {g.unit}: BSN fails the 11-proof")
        if g.kind == "IBAN" and not is_valid_iban(v):
            problems.append(f"unit {g.unit}: IBAN fails mod-97")
    for u, gs in by_unit.items():
        gs = sorted(gs, key=lambda g: g.start)
        problems += [f"unit {u}: overlapping spans" for a, b in itertools.pairwise(gs) if b.start < a.end]
    return problems


def wilson_upper(k: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 1.0
    p = k / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return min(1.0, (centre + margin) / (1 + z * z / n))


@dataclass
class Result:
    leaks: Counter[tuple[str, str]]  # (company, kind) -> leaks
    totals: Counter[tuple[str, str]]
    over: Counter[str]  # masked spans overlapping no gold, per type
    masked_spans: Counter[str]
    leak_layers: Counter[tuple[str, str]]  # (kind, layer that would have had to find it)
    seconds: float = 0.0
    recogniser_calls: int = 0
    writer_total: int = 0
    writer_leaks: int = 0
    over_examples: dict[str, Counter[str]] = field(default_factory=dict)


def measure(
    p: Planted,
    masker: Masker,
    detect: Callable[[str], Sequence[Found]],
    companies: Sequence[str] | None = None,
) -> Result:
    import time

    res = Result(Counter(), Counter(), Counter(), Counter(), Counter())
    by_unit: dict[int, list[Gold]] = {}
    for g in p.gold:
        by_unit.setdefault(g.unit, []).append(g)
    t0 = time.monotonic()
    for u, text in enumerate(p.texts):
        if companies is not None and p.company[u] not in companies:
            continue
        found = detect(text)
        res.recogniser_calls += 1
        mt = masker.mask(text, found, count=False)
        covered = [(s.o0, s.o1) for s in mt.spans]
        for g in by_unit.get(u, []):
            res.totals[(g.company, g.kind)] += 1
            # a leak: any character of the gold span outside every placeholder
            inside = all(any(a <= i < b for a, b in covered) for i in range(g.start, g.end) if not text[i].isspace())
            if not inside:
                res.leaks[(g.company, g.kind)] += 1
                layer = "patterns" if pattern_find(text[g.start : g.end]) else "recogniser"
                res.leak_layers[(g.kind, layer)] += 1
        golds = [(g.start, g.end) for g in by_unit.get(u, [])]
        for name in WRITER_NAMES.get(p.company[u], []):
            at = text.find(name)
            while at >= 0:
                golds.append((at, at + len(name)))
                res.writer_total += 1
                if not all(
                    any(a <= i < b for a, b in covered) for i in range(at, at + len(name)) if not text[i].isspace()
                ):
                    res.writer_leaks += 1
                at = text.find(name, at + len(name))
        for s in mt.spans:
            res.masked_spans[s.kind] += 1
            if not any(a < s.o1 and s.o0 < b for a, b in golds):
                res.over[s.kind] += 1
                if s.kind not in res.over_examples:
                    res.over_examples[s.kind] = Counter()
                res.over_examples[s.kind][" ".join(text[s.o0 : s.o1].split())] += 1
    res.seconds = time.monotonic() - t0
    return res


def summary(res: Result, companies: Sequence[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for kind in TYPES:
        n = sum(res.totals[(c, kind)] for c in companies)
        k = sum(res.leaks[(c, kind)] for c in companies)
        out[kind] = {"n": n, "leaks": k, "upper95": round(wilson_upper(k, n), 4)}
    return out


def payload_leaks(values: Sequence[str], requests: Sequence[str]) -> int:
    """Gold values found whole (whitespace collapsed, case folded) in any captured request."""
    norm = [" ".join(r.split()).casefold() for r in requests]
    return sum(1 for v in values if any(" ".join(v.split()).casefold() in r for r in norm))


def detector_fn(detector: Detector | None) -> Callable[[str], Sequence[Found]]:
    return detector.detect if detector is not None else (lambda t: [])
