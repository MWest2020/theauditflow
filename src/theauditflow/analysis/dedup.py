"""Duplicates and versions (spec document-dedup): exact groups by bytes and by text, near groups by similarity.

Exact: identical bytes, or identical normalised text. The member on the source configured first is
primary; the others are skipped with `duplicate_exact`. Near: Jaccard over five-word shingles at or
above the threshold (pairwise; fine at demo size, MinHash later). The most recently modified member
is primary; differences are listed per anchor.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass, field

from theauditflow.analysis.quotes import normalise

SHINGLE = 5


@dataclass(frozen=True)
class DocText:
    id: str
    order: int  # source position, then path: the first is primary of an exact group
    modified: str  # ISO date or ""
    bytes_sha256: str
    passages: tuple[tuple[str, str], ...]  # (anchor label, text)

    @property
    def text(self) -> str:
        return "\n\n".join(t for _, t in self.passages)


@dataclass
class Group:
    id: str
    kind: str  # exact | version
    primary: str
    members: list[str]
    differences: list[str] = field(default_factory=list)


def text_sha256(text: str) -> str:
    return hashlib.sha256(normalise(text).text.encode("utf-8")).hexdigest()


def shingles(text: str) -> frozenset[tuple[str, ...]]:
    words = normalise(text).text.split(" ")
    if len(words) < SHINGLE:
        return frozenset({tuple(words)}) if words and words[0] else frozenset()
    return frozenset(tuple(words[i : i + SHINGLE]) for i in range(len(words) - SHINGLE + 1))


def jaccard(a: frozenset[tuple[str, ...]], b: frozenset[tuple[str, ...]]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def similar_pairs(docs: Sequence[DocText], threshold: float) -> list[tuple[str, str, float]]:
    sh = {d.id: shingles(d.text) for d in docs}
    out = []
    for i, a in enumerate(docs):
        for b in docs[i + 1 :]:
            score = jaccard(sh[a.id], sh[b.id])
            if score >= threshold:
                out.append((a.id, b.id, score))
    return out


def _union(pairs: list[tuple[str, str]], ids: list[str]) -> list[list[str]]:
    parent = {i: i for i in ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs:
        parent[find(a)] = find(b)
    groups: dict[str, list[str]] = {}
    for i in ids:
        groups.setdefault(find(i), []).append(i)
    return [g for g in groups.values() if len(g) > 1]


def differences(primary: DocText, other: DocText, names: dict[str, str]) -> list[str]:
    """Passages that differ between two versions, by anchor, with both texts."""
    mine = {label: normalise(t).text for label, t in primary.passages}
    theirs = {label: normalise(t).text for label, t in other.passages}
    out = []
    for label in [*mine, *(k for k in theirs if k not in mine)]:
        a, b = mine.get(label), theirs.get(label)
        if a == b:
            continue
        if a is None:
            out.append(f"{label}: only in '{names[other.id]}'")
        elif b is None:
            out.append(f"{label}: only in '{names[primary.id]}'")
        else:
            out.append(f"{label}: '{_short(b)}' ('{names[other.id]}') against '{_short(a)}' ('{names[primary.id]}')")
    return out


def _short(text: str, limit: int = 160) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def find_groups(docs: Sequence[DocText], threshold: float, names: dict[str, str]) -> list[Group]:
    by_id = {d.id: d for d in docs}
    ordered = sorted(docs, key=lambda d: d.order)
    ids = [d.id for d in ordered]
    exact_pairs = []
    seen_bytes: dict[str, str] = {}
    seen_text: dict[str, str] = {}
    for d in ordered:
        th = text_sha256(d.text)
        if d.bytes_sha256 in seen_bytes:
            exact_pairs.append((seen_bytes[d.bytes_sha256], d.id))
        elif th in seen_text:
            exact_pairs.append((seen_text[th], d.id))
        seen_bytes.setdefault(d.bytes_sha256, d.id)
        seen_text.setdefault(th, d.id)
    groups: list[Group] = []
    in_exact: set[str] = set()
    for members in _union(exact_pairs, ids):
        members.sort(key=lambda i: by_id[i].order)
        groups.append(Group(id="", kind="exact", primary=members[0], members=members))
        in_exact.update(members[1:])
    # Near groups among the documents that remain (one member per exact group).
    rest = [d for d in ordered if d.id not in in_exact]
    near = similar_pairs(rest, threshold)
    for members in _union([(a, b) for a, b, _ in near], [d.id for d in rest]):
        members.sort(key=lambda i: (by_id[i].modified, -by_id[i].order), reverse=True)
        primary = by_id[members[0]]
        diffs = [line for m in members[1:] for line in differences(primary, by_id[m], names)]
        groups.append(Group(id="", kind="version", primary=members[0], members=members, differences=diffs))
    groups.sort(key=lambda g: (0 if g.kind == "exact" else 1, by_id[g.primary].order))
    for n, g in enumerate(groups, start=1):
        g.id = f"G{n}"
    return groups


def apply_primary_choices(
    groups: Sequence[Group], choices: Sequence[str], docs: Sequence[DocText], names: dict[str, str]
) -> None:
    """The auditor's choice of primary (document-dedup spec): per group, the newest chosen document that
    is still a member becomes primary; a version group's differences are listed against it again."""
    by_id = {d.id: d for d in docs}
    for g in groups:
        chosen = next((c for c in reversed(choices) if c in g.members), None)
        if chosen is None or chosen == g.primary:
            continue
        g.primary = chosen
        g.members = [chosen] + [m for m in g.members if m != chosen]
        if g.kind == "version":
            g.differences = [line for m in g.members[1:] for line in differences(by_id[chosen], by_id[m], names)]
