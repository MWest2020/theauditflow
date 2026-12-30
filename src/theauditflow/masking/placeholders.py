"""Placeholders (ADR 0014): `[<TYPE>-<CODE>]`, CODE ten characters of Crockford base32 (50 bits) from
HMAC-SHA256(workspace masking key, type + normalised value).

The same value gives the same placeholder in every passage and every scan of a workspace, and another one
in another workspace. No table from values to placeholders is stored: within one scan the worker keeps the
reverse map in memory, and it can be rebuilt from the stored text and the key.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import unicodedata

CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
CODE_LEN = 10
# A placeholder this product issues. Types are upper-case words with underscores.
PLACEHOLDER = re.compile(r"\[([A-Z][A-Z_]{1,23})-([0-9A-HJKMNP-TV-Z]{10})\]")
# Text in a document that looks like a placeholder (any bracketed TYPE-CODE, also with a wrong alphabet or
# length): masked as PLACEHOLDER_LIKE before any other layer, so a document cannot plant one (T22).
PLACEHOLDER_SHAPE = re.compile(r"\[[A-Za-z][A-Za-z_]{1,23}-[0-9A-Za-z]{1,16}\]")
# Look-alike brackets and dashes, mapped one character to one, so a planted placeholder written with
# fullwidth brackets or a Unicode hyphen is found too; and a code without brackets.
LOOKALIKE = str.maketrans(
    {
        "\uff3b": "[",
        "\uff3d": "]",
        "\u3010": "[",
        "\u3011": "]",
        "\u3014": "[",
        "\u3015": "]",
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\ufe63": "-",
        "\uff0d": "-",
    }
)
# A code in a document without brackets or with one of them, so a document cannot supply what restoration
# decodes as a placeholder that lost a bracket (UNBRACKETED below). The code must hold a digit: without
# one, a type word, a hyphen and a ten-letter word (`project-management`, `email-signatures`,
# `project-documenten`) is an ordinary hyphenated word, not a code (`is_word_code`).
BARE_CODE = re.compile(r"(?<!\w)\[?([A-Za-z][A-Za-z_]{1,23})-((?=[A-Za-z]{0,9}[0-9])[0-9A-Za-z]{10})\]?(?!\w)")
# One of our placeholders as a model may send it back with a bracket lost: `PERSON-K7Q2XD9M3A`,
# `PERSON-K7Q2XD9M3A]` or `[PERSON-K7Q2XD9M3A`. Exactly our type and code alphabets, as a whole word (a
# possessive "'s" or a punctuation mark may follow). Restoration decodes it only when the request it
# answers carried that exact placeholder.
UNBRACKETED = re.compile(
    r"(?P<open>\[)?(?<![\w\-])(?P<type>[A-Z][A-Z_]{1,23})-(?P<code>[0-9A-HJKMNP-TV-Z]{10})(?![\w\-])(?P<close>\])?"
)


def is_word_code(code: str) -> bool:
    """A code part without a digit: read as a word (`PROJECT-MANAGEMENT`), not as a code, unless it is
    exactly one of the request's own placeholders. About one issued code in 42 has no digit
    ((22/32)^10); such a code is still restored on an exact same-request match, and a document that
    holds one without brackets is left as written: matching it needs the workspace key."""
    return not any(c.isdigit() for c in code)


# Anything placeholder-shaped in model text that restoration does not know becomes this.
UNKNOWN_REFERENCE = "[unknown reference]"

TYPES = ("PERSON", "ADDRESS", "POSTCODE", "EMAIL", "PHONE", "IBAN", "BSN", "URL", "ORG", "SYSTEM", "PROJECT")
PLACEHOLDER_LIKE = "PLACEHOLDER_LIKE"
TYPE_NAME = re.compile(r"^[A-Z][A-Z_]{1,23}$")

_PUNCT = " \t\r\n.,;:!?\"'()[]{}<>\u00ab\u00bb\u201c\u201d\u2018\u2019"


def normalised(value: str) -> str:
    """NFKC, case folded, whitespace collapsed, surrounding punctuation dropped."""
    v = unicodedata.normalize("NFKC", value).casefold()
    v = " ".join(v.split())
    return v.strip(_PUNCT)


def _base32(data: bytes, n: int) -> str:
    bits = int.from_bytes(data, "big")
    total = len(data) * 8
    out = []
    for i in range(n):
        shift = total - 5 * (i + 1)
        out.append(CROCKFORD[(bits >> shift) & 31])
    return "".join(out)


def code_for(key: bytes, kind: str, value: str) -> str:
    digest = hmac.new(key, f"{kind}\x00{normalised(value)}".encode(), hashlib.sha256).digest()
    return _base32(digest[:8], CODE_LEN)


def placeholder_for(key: bytes, kind: str, value: str) -> str:
    return f"[{kind}-{code_for(key, kind, value)}]"


def workspace_key(secret: bytes, workspace_id: str) -> bytes:
    """The workspace's masking key, derived from the instance secret. Stands in for a data key through the
    KMS port (ADR 0010) until that port exists; the secret never leaves the process environment."""
    return hmac.new(secret, f"masking-key:v1:{workspace_id}".encode(), hashlib.sha256).digest()
