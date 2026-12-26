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
