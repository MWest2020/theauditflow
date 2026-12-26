"""Layer 2: validated patterns (ADR 0014).

BSN (11-proof), IBAN (mod-97), e-mail and the Dutch postcode with its post-box exception are ported from
Wordsworth's `detectors.py` (MIT License, Copyright (c) 2026 Mark West; see
docs/reference/dependencies.md). Changed here: IBANs written in groups of four, BSNs written with dots or
spaces, a postcode followed by its house number masked as one span, phone numbers, street with house
number, and URLs whose path names a person. Every detector returns spans; none prints a value.

A shape-only match that fails its validation (a nine-digit number that fails the 11-proof, a string that
fails mod-97) is left alone.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

VERSION = "patterns-2"

_BSN_WEIGHTS = (9, 8, 7, 6, 5, 4, 3, 2, -1)
# Nine digits, or 3-3-3 / 4-2-3 groups with a dot or a space (as on letters and forms).
_BSN_RE = re.compile(r"(?<![\w.])(?:\d{9}|\d{3}\.\d{3}\.\d{3}|\d{4} \d{2} \d{3})(?![\w])")
# Two letters, two check digits, then the account in one run or in groups of four.
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:[A-Z0-9]{11,30}|(?: [A-Z0-9]{4}){2,7}(?: [A-Z0-9]{1,3})?)\b")
_EMAIL_RE = re.compile(r"(?<![\w.%+-])[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
# Dutch postcode: four digits (never starting at 0) plus two capital letters, an optional space, and an
# optional house number right after it ("1404 GZ 12" in a form). Case-sensitive on the letters: in prose
# `1404 gz` almost never is a postcode. SA, SD and SS are not issued.
_POSTCODE_RE = re.compile(r"\b[1-9]\d{3} ?(?!SA|SD|SS)[A-Z]{2}\b(?: \d{1,5}[a-z]?\b)?")
# "Postbus 250, " right before the postcode: an organisation's public address, left alone (Wordsworth).
_POSTBUS_RE = re.compile(r"[Pp]ostbus\s+\d+[,.\s|]{1,4}$")
# A street with a house number: a capitalised word ending in a common street suffix (Dutch or English),
# optionally after one or two words ("Burgemeester de Vlugtlaan"), then a number.
_STREET_SUFFIX = (
    r"(?:straat|weg|laan|plein|gracht|kade|singel|dijk|pad|steeg|hof|park|dreef|markt|baan|wal|veld|erf|"
    r"ring|plantsoen|boulevard|allee|haven|burgwal|dam|polder|akker|bos|hoek|kamp|zijde)"
)
_STREET_RE = re.compile(
    r"\b(?:[A-Z][a-zà-ÿ]+ (?:(?:van|de|der|den|het|ter|ten|te) )*)?[A-Z][a-zà-ÿ]*"
    + _STREET_SUFFIX
    + r" \d{1,5}(?: ?[a-zA-Z]\b|-\d{1,4})?\b"
    r"|\b\d{1,5} [A-Z][a-z]+(?: [A-Z][a-z]+)? (?:Street|Road|Lane|Avenue|Drive|Close|Way|Square)\b"
)
# Phone: Dutch (+31, 0031 or 0, then nine digits, with spaces, dashes or brackets) and international
# (+ country code, 7 to 13 digits). Not inside a longer number or a date.
_PHONE_RE = re.compile(
    r"(?<![\w+])(?:(?:\+|00)31[ -]?(?:\(0\)[ -]?)?|\(?0)(?:\d[ -]?\)?[ -]?){8}\d(?![\w])"
    r"|(?<![\w+])\+(?!31)[1-9]\d{0,2}(?:[ -]?\d){7,13}(?![\w])"
)
# A URL whose path carries a person: /in/<name>, /users/<name>, /personal/<name>, /files/<user>/, ~name.
_URL_RE = re.compile(
    r"\bhttps?://[^\s/<>\"']+(?:/[^\s<>\"']*)?/(?:in|users?|personal|people|profile|files)/[^\s/<>\"']+[^\s<>\"']*"
    r"|\bhttps?://[^\s/<>\"']+/~[^\s<>\"']+"
)


# Initials with a surname ("A.C. van Vos", "U.R. van 't Haddou", "Z. Hendriks"): the form the recogniser
# missed most in the evaluation of 26 December 2026 (added after the held-out measurement, patterns-2).
# Not company forms such as B.V. or N.V.
_PARTICLES = r"(?:van|de|der|den|het|ter|ten|te|'t|el|al|le|la|du|da|di|von|zu)"
_INITIALS_RE = re.compile(
    r"(?<![\w.])(?!(?:B\.V|N\.V|V\.O\.F|C\.V|U\.A|B\.A|W\.A)\.)(?:[A-Z]\.){1,4} ?(?:" + _PARTICLES + r" )*"
    r"[A-Z][a-zà-ÿ]+(?:[- ][A-Z][a-zà-ÿ]+)?\b"
)


def is_valid_bsn(candidate: str) -> bool:
    digits = candidate.replace(".", "").replace(" ", "")
    if len(digits) != 9 or not digits.isdigit() or int(digits) == 0:
        return False
    return sum(int(d) * w for d, w in zip(digits, _BSN_WEIGHTS, strict=True)) % 11 == 0


def is_valid_iban(candidate: str) -> bool:
    c = candidate.replace(" ", "")
    if not 15 <= len(c) <= 34:
        return False
    rearranged = c[4:] + c[:4]
    try:
        numeric = "".join(str(int(ch, 36)) for ch in rearranged)
    except ValueError:
        return False
    return int(numeric) % 97 == 1


def _not_postbus(text: str, start: int) -> bool:
    return _POSTBUS_RE.search(text[max(0, start - 40) : start]) is None


def _phone_ok(value: str) -> bool:
    digits = sum(ch.isdigit() for ch in value)
    return 9 <= digits <= 15


Context = Callable[[str, int], bool]


@dataclass(frozen=True)
class Detector:
    kind: str
    pattern: re.Pattern[str]
    validate: Callable[[str], bool] | None = None
    context: Context | None = None


# Order matters only for reading: overlapping spans are merged by the masker.
DETECTORS: tuple[Detector, ...] = (
    Detector("EMAIL", _EMAIL_RE),
    Detector("URL", _URL_RE),
    Detector("IBAN", _IBAN_RE, is_valid_iban),
    Detector("BSN", _BSN_RE, is_valid_bsn),
    Detector("ADDRESS", _STREET_RE),
    Detector("POSTCODE", _POSTCODE_RE, None, _not_postbus),
    Detector("PHONE", _PHONE_RE, _phone_ok),
    Detector("PERSON", _INITIALS_RE),
)


def find(text: str) -> list[tuple[str, int, int]]:
    """Every validated hit as (type, start, end)."""
    out: list[tuple[str, int, int]] = []
    for d in DETECTORS:
        for m in d.pattern.finditer(text):
            value = m.group(0)
            if d.validate is not None and not d.validate(value):
                continue
            if d.context is not None and not d.context(text, m.start()):
                continue
            out.append((d.kind, m.start(), m.end()))
    return out
