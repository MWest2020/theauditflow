"""Layer 3: named-entity recognition behind a `Detector` port (ADR 0014).

The adapter calls our own, unmodified OpenAnonymiser Light instance (`POST /api/v1/analyze`), which runs
spaCy `nl_core_news_lg` and the GLiNER PII model locally. Only person names and street addresses are
kept; its own pattern recognisers are off (layer 2 covers that). The service strips the text before it
analyses it, so its offsets are relative to the text without leading whitespace: the adapter adds the
leading whitespace back and checks every span against the text it sent. Long passages are sent in parts
of at most `CHUNK_CHARS`, cut at whitespace (GLiNER's attention grows with the square of the length).

Unreachable, an error, a timeout after one retry, or an offset that does not line up: `MaskingUnavailable`.
Nothing falls back to fewer layers.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Protocol

import httpx

CHUNK_CHARS = 4_000
OVERLAP = 200  # a name cut by a part boundary is whole in the next part
KEEP = {"PERSON": "PERSON", "STREET_ADDRESS": "ADDRESS"}


class MaskingUnavailable(Exception):
    """Masking could not run; no model call may be made for this scan."""


@dataclass(frozen=True)
class Found:
    kind: str
    start: int
    end: int


class Detector(Protocol):
    version: str

    def detect(self, text: str) -> list[Found]: ...


def _parts(text: str, limit: int = CHUNK_CHARS, overlap: int = OVERLAP) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    at = 0
    while at < len(text):
        end = min(len(text), at + limit)
        if end < len(text):
            cut = text.rfind(" ", at + limit // 2, end)
            cut = max(cut, text.rfind("\n", at + limit // 2, end))
            end = cut + 1 if cut > at else end
        out.append((at, text[at:end]))
        if end >= len(text):
            break
        nxt = max(at + 1, end - overlap)
        space = text.find(" ", nxt, end)
        at = space + 1 if space >= 0 else nxt
    return out


class OpenAnonymiserDetector:
    def __init__(
        self, url: str, timeout_s: float = 60.0, language: str = "nl", client: httpx.Client | None = None
    ) -> None:
        self.url = url.rstrip("/") + "/api/v1/analyze"
        self.timeout_s, self.language = timeout_s, language
        self.client = client or httpx.Client(timeout=timeout_s, follow_redirects=False, trust_env=False)
        self.version = f"openanonymiser:{language}:persons-addresses-1"

    def _call(self, text: str) -> list[dict[str, object]]:
        last: Exception | None = None
        for attempt in range(2):  # one retry
            try:
                r = self.client.post(
                    self.url,
                    json={"text": text, "language": self.language, "entities": ["PERSON", "STREET_ADDRESS"]},
                    timeout=self.timeout_s,
                )
                if r.status_code != 200:
                    raise MaskingUnavailable(f"recogniser answered HTTP {r.status_code}")
                body = r.json()
                found = body.get("pii_entities") if isinstance(body, dict) else None
                if not isinstance(found, list) or not all(isinstance(e, dict) for e in found):
                    raise MaskingUnavailable("recogniser answer has no list of entities")
                return found
            except (httpx.HTTPError, ValueError, MaskingUnavailable) as exc:
                last = exc
                if attempt == 0:
                    time.sleep(0.5)
        raise MaskingUnavailable(f"recogniser unavailable: {type(last).__name__}: {str(last)[:120]}")

    def detect(self, text: str) -> list[Found]:
        out: list[Found] = []
        for base, part in _parts(text):
            if not part.strip():
                continue
            lead = len(part) - len(part.lstrip())
            stripped = part.strip()
            for ent in self._call(part):
                kind = KEEP.get(str(ent.get("entity_type", "")))
                start, end = ent.get("start"), ent.get("end")
                if not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end <= len(stripped):
                    raise MaskingUnavailable("recogniser returned an offset outside the text")
                if stripped[start:end] != ent.get("text"):
                    raise MaskingUnavailable("recogniser offsets do not line up with the text")
                if kind is not None:
                    out.append(Found(kind, base + lead + start, base + lead + end))
        return sorted(set(out), key=lambda f: (f.start, f.end, f.kind))


class StaticDetector:
    """Finds the listed names wherever they occur (tests, and the offline evaluation's stand-in)."""

    def __init__(self, names: dict[str, str] | None = None, version: str = "static-1") -> None:
        self.names = names or {}
        self.version = version
        self.calls = 0

    def detect(self, text: str) -> list[Found]:
        self.calls += 1
        out: list[Found] = []
        for value, kind in self.names.items():
            at = text.find(value)
            while at >= 0:
                out.append(Found(kind, at, at + len(value)))
                at = text.find(value, at + len(value))
        return out


class DownDetector:
    version = "down"

    def detect(self, text: str) -> list[Found]:
        raise MaskingUnavailable("recogniser unavailable: not configured")
