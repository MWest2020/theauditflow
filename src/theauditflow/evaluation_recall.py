"""Passage recall (openspec/changes/add-passage-recall): did the passage triage needed reach it?

Gold passages are built by code from files already in the repository, without a model: for the three lab
companies, a passage of a fact's document that contains the writer's verified quote after normalisation
(a quote split over two passages is reported apart); for the framework sets, the gold evidence documents
of `expected.yaml` (document-level recall, never mixed with passage recall).

Step 1 (`candidates`) is code, so its recall is measured here without a model call, also inside haystacks of
250 and 1,000 documents built from a seed: off-topic material (generated minutes, project notes, HR and
facility texts) and same-subject documents of other organisations. Step 2 and triage are measured from the
passage keys a scan stores per requirement (`proposal.trace`) and from a run's verified quotes.
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from theauditflow.analysis import pipeline as pl
from theauditflow.analysis.quotes import normalise
from theauditflow.config import REPO_ROOT
from theauditflow.extract import extract
from theauditflow.packs.importer import import_standard
from theauditflow.packs.loader import OwnRequirement, load_packs

LAB = REPO_ROOT / "notebooks"
COMPANIES = ("saas-40", "municipality", "manufacturer")
FRAMEWORKS = ("bio104", "ensia", "iso-cloud-privacy", "nen7510", "soc2")
NORDKADE = REPO_ROOT / "eval" / "own-standard" / "nordkade-baseline-2.1.md"


class GoldError(Exception):
    pass


@dataclass
class RecallSet:
    name: str
    docs: list[pl.DocInput]
    items: list[pl.ScopeItem]
    # requirement key -> per gold fact, the keys of the passages that hold it (passage level), or the gold
    # document ids (document level, framework sets)
    gold: dict[str, list[frozenset[str]]]
    level: str  # "passage" or "document"
    split: set[str] = field(default_factory=set)  # requirements with a fact split over two passages
    kind: dict[str, str] = field(default_factory=dict)  # document id -> kind (evaluation only)
    originals: set[str] = field(default_factory=set)  # document ids of the set itself (not distractors)


def _n(text: str) -> str:
    return normalise(text).text


def _doc(doc_id: str, name: str, text: str) -> pl.DocInput:
    media = "text/markdown" if name.endswith(".md") else "text/plain"
    ex = extract(name, media, text.encode("utf-8"))
    passages = tuple(pl.PassageRef(doc_id, "v", p.ordinal, p.label, p.text) for p in ex.passages)
    return pl.DocInput(doc_id, name, media, passages)


def nordkade_items() -> list[pl.ScopeItem]:
    res = import_standard(NORDKADE.name, "text/markdown", NORDKADE.read_bytes(), isolated=False)
    items = []
    for r in res.requirements:
        if not r.included:
            continue
        req = OwnRequirement(
            clause=r.clause,
            theme=r.theme,
            label=r.label,
            question=r.text,
            documented_information_required=r.documented_information_required,
            search_terms=[r.label, r.text],
        )
        items.append(pl.ScopeItem(f"own:{r.clause}", "own", "NISB 2.1", req))
    return items


def lab_set(company: str, root: Path = LAB) -> RecallSet:
    spec = yaml.safe_load((root / "companies" / f"{company}.yaml").read_text(encoding="utf-8"))
    gold = yaml.safe_load((root / "generated" / company / "gold.yaml").read_text(encoding="utf-8"))
    base = root / "generated" / company / "documents"
    docs = []
    kinds = {}
    for did, d in spec["documents"].items():
        path = base / spec["folder"] / d["file"]
        docs.append(_doc(did, d["file"], path.read_text(encoding="utf-8")))
        kinds[did] = str(d.get("kind", "other"))
    by_id = {d.id: d for d in docs}
    out: dict[str, list[frozenset[str]]] = {}
    split: set[str] = set()
    for clause, g in gold["gold"].items():
        facts = []
        for i, q in enumerate(g.get("quotes") or []):
            d = by_id[q["doc"]]
            nq = _n(q["text"])
            hit = frozenset(pl.passage_key(p) for p in d.passages if nq in _n(p.text))
            if not hit:
                joined = [
                    (a, b) for a, b in zip(d.passages, d.passages[1:], strict=False) if nq in _n(a.text + " " + b.text)
                ]
                if not joined:
                    raise GoldError(f"{company}: requirement {clause}, fact {i + 1}: quote found in no passage")
                split.add(f"own:{clause}")
                hit = frozenset(pl.passage_key(p) for pair in joined for p in pair)
            facts.append(hit)
        out[f"own:{clause}"] = facts
    return RecallSet(company, docs, nordkade_items(), out, "passage", split, kinds, {d.id for d in docs})


def framework_set(name: str) -> RecallSet:
    folder = REPO_ROOT / "eval" / "frameworks" / name
    expected = yaml.safe_load((folder / "expected.yaml").read_text(encoding="utf-8"))
    docs = [
        _doc(gid, Path(rel).name, (folder / "documents" / "files" / rel).read_text(encoding="utf-8"))
        for gid, rel in expected["files"].items()
        if (folder / "documents" / "files" / rel).suffix in (".md", ".txt")
    ]
    packs = load_packs(REPO_ROOT / "normpacks")
    items, gold = [], {}
    for pack_id, reqs in expected["requirements"].items():
        pack = packs[pack_id]
        by = pack.by_clause()
        for clause, r in reqs.items():
            if clause not in by or not r.get("evidence"):
                continue
            key = f"{pack_id}:{clause}"
            items.append(pl.ScopeItem(key, pack_id, pack.short_name, by[clause]))
            gold[key] = [frozenset(r["evidence"])]
    return RecallSet(name, docs, items, gold, "document", set(), {}, {d.id for d in docs})


# --- haystacks ----------------------------------------------------------------------------------------

_OFF_TOPICS = {
    "minutes": ["canteen menu", "summer party", "parking spaces", "coffee machine", "office plants", "team outing"],
    "project": ["new website colours", "brochure print run", "trade fair stand", "logo refresh", "newsletter layout"],
    "hr": ["holiday allowance", "birthday cards", "bicycle scheme", "pension information evening", "lease cars"],
    "facility": ["window cleaning", "heating schedule", "furniture order", "lift maintenance", "waste collection"],
}
_FILLER = (
    "The group discussed the {t} at length. {p} proposed a new approach for the {t} and asked for comments "
    "before the next meeting. The budget for the {t} stays as agreed in spring. Several colleagues asked "
    "whether the {t} could start earlier; {p} will check the planning with the supplier and report back. "
    "No decision was needed today. The {t} will be on the agenda again in {m}."
)
_PEOPLE = ["Ilse", "Bram", "Noor", "Daan", "Fenna", "Sem", "Lotte", "Jesse", "Mila", "Thijs"]
_MONTHS = ["February", "April", "June", "September", "November"]


def off_topic_doc(rng: random.Random, n: int) -> pl.DocInput:
    kind = rng.choice(sorted(_OFF_TOPICS))
    topic = rng.choice(_OFF_TOPICS[kind])
    paras = [f"# {kind.title()} note {n}: {topic}"]
    for _ in range(rng.randint(4, 14)):
        paras.append(_FILLER.format(t=topic, p=rng.choice(_PEOPLE), m=rng.choice(_MONTHS)))
    return _doc(f"X{n:04d}", f"{kind} note {n}.md", "\n\n".join(paras))


def same_subject_docs(exclude: str) -> list[pl.DocInput]:
    """Other organisations' documents on the same subjects, renamed, never of the excluded company."""
    out = []
    for c in COMPANIES:
        if c == exclude:
            continue
        for d in lab_set(c).docs:
            out.append(
                pl.DocInput(
                    f"S-{c}-{d.id}",
                    f"{c} {d.name}",
                    d.media_type,
                    tuple(pl.PassageRef(f"S-{c}-{d.id}", "v", p.ordinal, p.label, p.text) for p in d.passages),
                )
            )
    for f in FRAMEWORKS:
        for d in framework_set(f).docs:
            did = f"S-{f}-{d.id}"
            out.append(
                pl.DocInput(
                    did,
                    f"{f} {d.name}",
                    d.media_type,
                    tuple(pl.PassageRef(did, "v", p.ordinal, p.label, p.text) for p in d.passages),
                )
            )
    rs = REPO_ROOT / "eval" / "realsize" / "files"
    for i, path in enumerate(sorted(rs.rglob("*"))):
        if path.suffix in (".md", ".txt"):
            out.append(_doc(f"S-rs-{i:03d}", f"realsize {path.name}", path.read_text(encoding="utf-8")))
    return out


def haystack(base: RecallSet, size: int, kind: str, seed: int = 1) -> RecallSet:
    """The set's own documents among distractors up to `size` documents, deterministically from `seed`."""
    rng = random.Random(f"{seed}:{base.name}:{size}:{kind}")  # noqa: S311 - a seeded test set, not a secret
    need = max(0, size - len(base.docs))
    if kind == "off_topic":
        extra = [off_topic_doc(rng, i) for i in range(need)]
    elif kind == "same_subject":
        pool = same_subject_docs(base.name)
        extra = []
        for i in range(need):  # repeat the pool with new ids when it is smaller than needed
            d = pool[i % len(pool)]
            did = f"{d.id}#{i // len(pool)}"
            extra.append(
                pl.DocInput(
                    did,
                    d.name,
                    d.media_type,
                    tuple(pl.PassageRef(did, "v", p.ordinal, p.label, p.text) for p in d.passages),
                )
            )
        rng.shuffle(extra)
    else:
        raise ValueError(kind)
    docs = list(base.docs) + extra
    rng.shuffle(docs)
    return RecallSet(
        f"{base.name}+{kind}-{size}", docs, base.items, base.gold, base.level, base.split, base.kind, base.originals
    )


# --- measurement --------------------------------------------------------------------------------------


def _found(rs: RecallSet, key: str, present: Iterable[pl.PassageRef]) -> tuple[bool, float]:
    facts = rs.gold.get(key) or []
    if not facts:
        return False, 0.0
    if rs.level == "document":
        docs = {p.document_id for p in present}
        hits = [bool(f & docs) for f in facts]
    else:
        keys = {pl.passage_key(p) for p in present}
        hits = [bool(f & keys) for f in facts]
    return any(hits), sum(hits) / len(hits)


@dataclass
class Row:
    key: str
    found: bool
    share: float
    passages: int
    kept: int
    length_third: int | None
    position: int | None
    kind: str | None


def _thirds(values: dict[str, int]) -> dict[str, int]:
    order = sorted(values, key=lambda k: values[k])
    n = len(order)
    return {k: min(2, (i * 3) // max(1, n)) for i, k in enumerate(order)}


def step1(rs: RecallSet, limit: int = 200, method: str = "count") -> list[Row]:
    """Recall after `candidates`, per requirement with gold, with the breakdowns (no model call)."""
    from theauditflow.analysis.prefilter import Bm25Index

    index = Bm25Index.build(rs.docs) if method == "bm25" else None
    lengths = _thirds({d.id: sum(len(p.text) for p in d.passages) for d in rs.docs if d.id in rs.originals})
    by_key = {pl.passage_key(p): (d, p) for d in rs.docs for p in d.passages}
    rows = []
    for item in rs.items:
        facts = rs.gold.get(item.key) or []
        if not facts or item.key in rs.split:
            continue
        picked, total = pl.candidates(item, rs.docs, limit, index)
        found, share = _found(rs, item.key, picked)
        third = pos = None
        kind = None
        if rs.level == "passage":
            d, p = by_key[sorted(next(iter(facts)))[0]]
            third = lengths.get(d.id)
            pos = min(2, (p.ordinal * 3) // max(1, len(d.passages)))
            kind = rs.kind.get(d.id)
        else:
            gid = sorted(next(iter(facts)))[0]
            third = lengths.get(gid)
        rows.append(Row(item.key, found, share, total, len(picked), third, pos, kind))
    return rows


def summarise(rows: Sequence[Row]) -> dict[str, Any]:
    def cell(sel: list[Row]) -> dict[str, Any]:
        n = len(sel)
        return {
            "n": n,
            "found": sum(r.found for r in sel),
            "recall": round(sum(r.found for r in sel) / n, 3) if n else None,
            "conclusive": n >= 10,
        }

    out: dict[str, Any] = {"all": cell(list(rows))}
    for name, attr in (("length_third", "length_third"), ("position", "position"), ("kind", "kind")):
        values = sorted({getattr(r, attr) for r in rows if getattr(r, attr) is not None}, key=str)
        out[name] = {str(v): cell([r for r in rows if getattr(r, attr) == v]) for v in values}
    out["passages"] = max((r.passages for r in rows), default=0)
    out["cut"] = any(r.kept < r.passages for r in rows)
    return out


def from_trace(rs: RecallSet, traces: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Recall after candidates and after selection from the keys a scan stored (`proposal.trace`), with the
    rank of the gold passage within its selection part and the part failures. Passage level only."""
    after_c = after_s = n = 0
    ranks: Counter[str] = Counter()
    failures = kept_by_failure = 0
    for key, facts in rs.gold.items():
        t = traces.get(key)
        if not facts or t is None or key in rs.split:
            continue
        n += 1
        gold = set().union(*facts)
        cands = set(t.get("candidates") or [])
        sel = set(t.get("selected") or t.get("candidates") or [])
        after_c += bool(gold & cands)
        after_s += bool(gold & sel)
        for part in t.get("parts") or []:
            if part.get("failed"):
                failures += 1
                kept_by_failure += len(part.get("picks") or [])
            picks = part.get("picks") or []
            for g in gold & set(part.get("keys") or []):
                ranks[str(picks.index(g) + 1) if g in picks else "not picked"] += 1
    return {
        "requirements": n,
        "after_candidates": after_c,
        "after_selection": after_s,
        "rank_in_part": dict(ranks),
        "part_failures": failures,
        "kept_because_of_failures": kept_by_failure,
    }


def triage_recall(rs: RecallSet, run: dict[str, Any]) -> dict[str, Any]:
    """Whether triage quoted a gold passage, from a lab run's overview (verified quotes with their text)."""
    names = {d.name: d for d in rs.docs}
    n = quoted = 0
    for r in run["overview"]["triage"]["requirements"]:
        key = "own:" + r["clause"]
        facts = rs.gold.get(key) or []
        if not facts or key in rs.split:
            continue
        n += 1
        gold = set().union(*facts)
        for q in r.get("quotes") or []:
            d = names.get(q.get("document_name", ""))
            if d is None:
                continue
            nq = _n(q["text"])
            if any(pl.passage_key(p) in gold and nq in _n(p.text) for p in d.passages):
                quoted += 1
                break
    return {"requirements": n, "triage_quoted_gold": quoted}


# --- report ------------------------------------------------------------------------------------------


def _pct(cell: dict[str, Any]) -> str:
    if not cell["n"]:
        return "-"
    mark = "" if cell["conclusive"] else " (n<10)"
    return f"{cell['found']}/{cell['n']}{mark}"


def lab_runs(company: str) -> list[dict[str, Any]]:
    import json

    folder = LAB / "runs" / company
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("run-*.json"))]


def report(limit: int = 200, seed: int = 1) -> str:
    lines = [
        "## Step 1 (`candidates`) on the sets as they are",
        "",
        "| Set | Level | Passages | Cut applies | Requirements with gold | Found after step 1 |",
        "|---|---|---|---|---|---|",
    ]
    for c in COMPANIES:
        rs = lab_set(c)
        s = summarise(step1(rs, limit))
        lines.append(
            f"| {c} | passage | {s['passages']} | {'yes' if s['cut'] else 'no'} | {s['all']['n']} | {_pct(s['all'])} |"
        )
    for f in FRAMEWORKS:
        rs = framework_set(f)
        s = summarise(step1(rs, limit))
        lines.append(
            f"| {f} | document | {s['passages']} | {'yes' if s['cut'] else 'no'} | {s['all']['n']} | {_pct(s['all'])} |"
        )
    lines += [
        "",
        "## Step 1 inside haystacks (no model call)",
        "",
        f"Seed {seed}, cap `TRIAGE_MAX_PASSAGES={limit}`. Length third and position are of the gold passage's "
        "document (0 shortest or first, 2 longest or last).",
        "",
        "| Company | Haystack | Documents | Passages | Found, count | Length 0 / 1 / 2 | Position 0 / 1 / 2 "
        "| Found, BM25 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in COMPANIES:
        base = lab_set(c)
        for kind in ("off_topic", "same_subject"):
            for size in (250, 1000):
                h = haystack(base, size, kind, seed)
                s = summarise(step1(h, limit))
                bm = summarise(step1(h, limit, "bm25"))
                thirds = " / ".join(_pct(s["length_third"].get(str(i), {"n": 0})) for i in range(3))
                pos = " / ".join(_pct(s["position"].get(str(i), {"n": 0})) for i in range(3))
                row = f"| {c} | {kind} | {size} | {s['passages']} | {_pct(s['all'])} | {thirds} | {pos} "
                lines.append(row + f"| {_pct(bm['all'])} |")
    lines += [
        "",
        "## Triage quoted a gold passage (stored lab runs of 25 December, no model call)",
        "",
        "| Company | Runs | Requirements with gold | Quoted a gold passage, per run |",
        "|---|---|---|---|",
    ]
    for c in COMPANIES:
        rs = lab_set(c)
        runs = lab_runs(c)
        got = [triage_recall(rs, r) for r in runs]
        if got:
            per = ", ".join(str(g["triage_quoted_gold"]) for g in got)
            lines.append(f"| {c} | {len(got)} | {got[0]['requirements']} | {per} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(report())
