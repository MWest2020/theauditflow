"""A local BM25 pre-filter for large scans (openspec/changes/add-passage-recall, group 3).

Replaces the raw word count of `candidates` only when a requirement's candidates exceed the cap; below it
nothing changes. Each passage is indexed with a context line built by code (`document: <name>; section:
<heading path>`), which the model never receives. BM25 weights rare words and corrects for passage length,
the two things the count lacks. Query and passages are both original text: the search is local, so
masking (ADR 0014) does not touch it. Off by default (`TRIAGE_PREFILTER=count`) until end recall over five
runs says otherwise.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from theauditflow.analysis.pipeline import DocInput, PassageRef, ScopeItem

_TOKEN = re.compile(r"[a-zà-ÿ0-9]{3,}", re.IGNORECASE)
K1 = 1.2
B = 0.75


def tokens(text: str) -> list[str]:
    return [w.lower() for w in _TOKEN.findall(text)]


@dataclass
class Bm25Index:
    passages: list[PassageRef]
    tf: list[Counter[str]]
    length: list[int]
    df: Counter[str]
    avg: float

    @staticmethod
    def build(docs: Sequence[DocInput]) -> Bm25Index:
        passages, tf, length = [], [], []
        df: Counter[str] = Counter()
        for d in docs:
            for p in d.passages:
                toks = tokens(f"document: {d.name}; section: {p.label}\n{p.text}")
                c = Counter(toks)
                passages.append(p)
                tf.append(c)
                length.append(len(toks))
                df.update(c.keys())
        avg = sum(length) / len(length) if length else 1.0
        return Bm25Index(passages, tf, length, df, avg)

    def scores(self, query: Sequence[str]) -> list[float]:
        n = len(self.passages)
        terms = set(query)
        idf = {t: math.log(1 + (n - self.df[t] + 0.5) / (self.df[t] + 0.5)) for t in terms if self.df[t]}
        out = []
        for c, ln in zip(self.tf, self.length, strict=True):
            s = 0.0
            norm = K1 * (1 - B + B * ln / self.avg)
            for t, w in idf.items():
                f = c.get(t)
                if f:
                    s += w * f * (K1 + 1) / (f + norm)
            out.append(s)
        return out

    def top(self, item: ScopeItem, limit: int) -> list[PassageRef]:
        r = item.req
        query = tokens(" ".join([*r.search_terms, r.label, r.question]))
        sc = self.scores(query)
        order = sorted(range(len(sc)), key=lambda i: -sc[i])[:limit]
        return [self.passages[i] for i in sorted(order)]
