"""Analysis steps of a scan (design: scan pipeline, steps 4 to 8): claims, landscape, contradictions,
triage, prepare. Pure with respect to storage: the worker loads documents, calls these, stores results.

Every model answer is checked by code before it counts:
- a quote counts only when it is found literally in the passage it cites, that passage was in the
  request, and the passage does not address an AI (`addresses_model`);
- ids in an answer must be ids that were sent;
- triage states follow the rules of `specs/triage/spec.md` (absence alone, no verified quote);
- priority, action types and ordering are set elsewhere by code, never by the model.

With masking on (ADR 0014) every passage carries its masked form and offset map: requests carry masked
passages, masked document names, masked quote slices and the model's own (masked) text of earlier steps;
quotes are verified against the masked passage and stored as the original slice; model text that is stored
is restored from the placeholders of the request that produced it (`call.restore`).
"""

from __future__ import annotations

import hashlib
import re
import sys
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Any, Protocol

from theauditflow.analysis.prefilter import Bm25Index
from theauditflow.analysis.quotes import MAX_QUOTE_CHARS, MIN_QUOTE_CHARS, normalise, verify_quote
from theauditflow.analysis.states import Basis, State
from theauditflow.analysis.topics import OTHER, ROLES, TOPICS, topic_label
from theauditflow.llm.port import LlmError, MaskingRefused, Role
from theauditflow.masking.mask import MaskedText
from theauditflow.packs.loader import OwnRequirement, PackRequirement
from theauditflow.prompts import Prompt, prompt


class BudgetExhausted(Exception):
    pass


class SelectionMemory(Protocol):
    """What the select role decided per requirement last time: passage key -> kept (see select_with_memory)."""

    def get(self, key: str) -> dict[str, bool] | None: ...

    def put(self, key: str, seen: dict[str, bool]) -> None: ...


class Caller(Protocol):
    """Makes one model call: cache, budget, retry, record. Returns the parsed, schema-valid answer. `shared`:
    how many leading characters of the content other calls of the scan start with too (prompt caching)."""

    def __call__(self, p: Prompt, content: str, meta: dict[str, Any], shared: int = 0) -> dict[str, Any]: ...


@dataclass(frozen=True)
class PassageRef:
    document_id: str
    version_id: str
    ordinal: int
    label: str
    text: str
    addresses_model: bool = False
    # The masked form and its offset map, when the workspace masks (ADR 0014); never part of equality.
    mask: MaskedText | None = field(default=None, compare=False, repr=False)
    # The label (a heading path from the document) as requests carry it, when masked.
    sent_label: str | None = field(default=None, compare=False)

    @property
    def sent(self) -> str:
        """The text a request carries."""
        return self.mask.masked if self.mask is not None else self.text


@dataclass(frozen=True)
class DocInput:
    id: str
    name: str
    media_type: str
    passages: tuple[PassageRef, ...]


@dataclass(frozen=True)
class QuoteRef:
    document_id: str
    version_id: str
    ordinal: int
    start: int
    end: int
    text: str  # the passage's own characters
    # The masked slice the model quoted, which later requests carry (None without masking).
    sent: str | None = field(default=None, compare=False)


@dataclass(frozen=True)
class Claim:
    id: str
    document_id: str
    topic: str
    statement: str
    quote: QuoteRef
    # A second topic when the subject belongs to two (a log retention period: logging and retention). It
    # widens the comparison only; the landscape and the stored claim use `topic`.
    also: str | None = None
    # The model's own wording with its placeholders, which later requests carry (None without masking).
    sent_statement: str | None = field(default=None, compare=False)


@dataclass(frozen=True)
class TopicStatement:
    topic: str
    text: str
    claim_ids: tuple[str, ...]


@dataclass(frozen=True)
class FoundContradiction:
    id: str
    topic: str
    claim_a: str
    claim_b: str
    explanation: str
    requirement_keys: tuple[str, ...]


@dataclass(frozen=True)
class Proposal:
    key: str
    state: State
    reason_code: str | None
    basis: Basis
    rationale: str
    quotes: tuple[QuoteRef, ...]
    candidates: int
    sent: int
    dropped_quotes: int = 0
    model_answer: dict[str, Any] | None = None
    sent_rationale: str | None = field(default=None, compare=False)
    # Passage keys after each step, for the recall measurement (no text): see `triage_requirement`.
    trace: dict[str, Any] | None = field(default=None, compare=False)


@dataclass(frozen=True)
class ActionProposal:
    key: str
    text: str
    questions: tuple[tuple[str, str], ...]  # (role, text)


@dataclass(frozen=True)
class ScopeItem:
    key: str  # "<pack id>:<clause>"
    pack_id: str
    standard_short: str
    req: PackRequirement
    # A customer's own standard with masking on: its label and text as requests carry them.
    sent_req: PackRequirement | None = field(default=None, compare=False)
    sent_short: str | None = field(default=None, compare=False)

    @property
    def out_req(self) -> PackRequirement:
        return self.sent_req or self.req

    @property
    def out_short(self) -> str:
        return self.sent_short or self.standard_short


@dataclass(frozen=True)
class Chapter:
    """One standard's requirements in scope under one `theme`: what a running scan shows as one part."""

    pack_id: str
    standard_short: str
    name: str
    items: tuple[ScopeItem, ...]


def chapters(scope: Sequence[ScopeItem]) -> list[Chapter]:
    """The scope by chapter, in the order each chapter first appears in it."""
    groups: dict[tuple[str, str], list[ScopeItem]] = {}
    for item in scope:
        groups.setdefault((item.pack_id, item.req.theme), []).append(item)
    return [Chapter(pack, items[0].standard_short, name, tuple(items)) for (pack, name), items in groups.items()]


@dataclass
class Counters:
    dropped_quotes: int = 0
    dropped_ids: int = 0
    failed_calls: int = 0
    masking_refused: int = 0
    cut_quotes: int = 0  # quotes that started or ended inside a placeholder (dropped, never widened)
    unknown_references: int = 0
    notes: list[str] = field(default_factory=list)


class Names(dict[str, str]):
    """Document names by id. `sent` holds the masked names that requests carry; the originals stay for
    the request's meta and for storage."""

    def __init__(self, names: dict[str, str], sent: dict[str, str] | None = None) -> None:
        super().__init__(names)
        self.sent = dict(sent or {})


def sent_name(names: dict[str, str], did: str) -> str:
    if isinstance(names, Names):
        return names.sent.get(did, names[did])
    return names[did]


def restore_text(call: Caller, text: str, content: str, counters: Counters) -> str:
    """Model text back to the original values, from the placeholders of the request that produced it."""
    fn = getattr(call, "restore", None)
    if fn is None:
        return text
    out, unknown = fn(text, content)
    counters.unknown_references += unknown
    return str(out)


def confine_text(call: Caller, text: str, content: str) -> str:
    fn = getattr(call, "confine", None)
    return str(fn(text, content)) if fn is not None else text


def _masking(call: Caller) -> bool:
    return getattr(call, "masker", None) is not None


def _masks(ids: dict[str, PassageRef]) -> dict[str, MaskedText]:
    return {k: p.mask for k, p in ids.items() if p.mask is not None}


NO_QUOTE_TEXT = "The AI gave no checkable quote; decide yourself."
FAILED_TEXT = "The AI call for this requirement failed; decide yourself or scan again."
BUDGET_TEXT = "The scan's token budget ran out before this requirement; scan again with a larger budget."
MASKING_REFUSED_TEXT = (
    "Masking found a value it should have replaced, so nothing was sent for this requirement; decide yourself."
)


def passage_block(pid: str, p: PassageRef) -> str:
    label = p.sent_label if p.sent_label is not None else p.label
    return f'<passage id="{pid}" anchor="{_attr(label)}">\n{p.sent}\n</passage>'


def _attr(s: str) -> str:
    return s.replace('"', "'").replace("<", "(").replace(">", ")")


def _check_quote(passages: dict[str, PassageRef], pid: str, quote_text: str, counters: Counters) -> QuoteRef | None:
    p = passages.get(pid)
    if p is None:
        counters.dropped_ids += 1
        return None
    if p.addresses_model:
        counters.dropped_quotes += 1
        return None
    if p.mask is not None:
        # Verified against what the model saw; stored as the original slice at the mapped offsets.
        mv = verify_quote(p.mask.masked, quote_text)
        if mv is None:
            counters.dropped_quotes += 1
            return None
        span = p.mask.to_original(mv.start, mv.end)
        if span is None:
            counters.dropped_quotes += 1
            counters.cut_quotes += 1
            return None
        a, b = span
        # the stored text must meet ADR 0005's limits too: a placeholder can be longer or shorter than its value
        if not MIN_QUOTE_CHARS <= len(normalise(p.text[a:b]).text) <= MAX_QUOTE_CHARS:
            counters.dropped_quotes += 1
            return None
        return QuoteRef(p.document_id, p.version_id, p.ordinal, a, b, p.text[a:b], mv.text)
    v = verify_quote(p.text, quote_text)
    if v is None:
        counters.dropped_quotes += 1
        return None
    return QuoteRef(p.document_id, p.version_id, p.ordinal, v.start, v.end, v.text)


def run_parallel[T, R](items: Sequence[T], fn: Callable[[T], R], workers: int) -> list[R]:
    if workers <= 1 or len(items) <= 1:
        return [fn(i) for i in items]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


# --- claims ---------------------------------------------------------------------------------------

TOPIC_LIST = "\n".join(f"- {k}: {v}" for k, v in TOPICS.items())


ClaimFound = tuple[str, str, QuoteRef, str | None, str | None]


def claims_for_document(call: Caller, doc: DocInput, counters: Counters, sent_doc_name: str = "") -> list[ClaimFound]:
    """One call per document. Returns (topic, statement, verified quote, second topic or None, the
    statement as the model wrote it when masking is on); unverifiable claims are dropped."""
    pr = prompt(Role.CLAIMS)
    ids = {f"p{i + 1}": p for i, p in enumerate(doc.passages)}
    topics = f"Topics:\n{TOPIC_LIST}\n\n"  # the same for every document
    content = (
        f'{topics}<document name="{_attr(sent_doc_name or doc.name)}">\n'
        + "\n".join(passage_block(k, p) for k, p in ids.items())
        + "\n</document>"
    )
    meta = {"document": doc.name, "passages": {k: p.text for k, p in ids.items()}, "masks": _masks(ids)}
    try:
        out = call(pr, content, meta, shared=len(topics))
    except LlmError:
        counters.failed_calls += 1
        counters.notes.append(f"claims failed for {doc.name}")
        return []
    except MaskingRefused:
        counters.masking_refused += 1
        counters.notes.append(f"claims refused by the masking guard for {doc.id}")
        return []
    masked = any(p.mask is not None for p in doc.passages)
    found: list[ClaimFound] = []
    for c in out.get("claims", []):
        q = _check_quote(ids, c["passage_id"], c["quote_text"], counters)
        if q is not None:
            also = c.get("also_topic")
            raw = c["statement"].strip()
            found.append(
                (
                    c["topic"],
                    restore_text(call, raw, content, counters),
                    q,
                    also if also in TOPICS and also != c["topic"] else None,
                    confine_text(call, raw, content) if masked else None,
                )
            )
    return found


def extract_claims(
    call: Caller, docs: Sequence[DocInput], counters: Counters, workers: int, names: dict[str, str] | None = None
) -> list[Claim]:
    results = run_parallel(
        docs, lambda d: claims_for_document(call, d, counters, sent_name(names, d.id) if names else ""), workers
    )
    claims: list[Claim] = []
    seen: set[tuple[str, int, int, int]] = set()
    ids_used: set[str] = set()
    for doc, found in zip(docs, results, strict=True):
        # Passage order, not the order the model listed them in: the same claims then make the same
        # summary and comparison requests (and hit the cache), whatever order a run returned them in.
        for topic, statement, q, also, raw in sorted(found, key=lambda f: (f[2].ordinal, f[2].start, f[2].end)):
            key = (doc.id, q.ordinal, q.start, q.end)
            if key in seen:
                continue
            seen.add(key)
            cid = claim_id(doc.id, q)
            while cid in ids_used:  # a different quote with the same short hash: lengthen until unique
                cid = claim_id(doc.id, q, len(cid) + 3)
            ids_used.add(cid)
            claims.append(Claim(cid, doc.id, topic, statement, q, also, raw))
    return claims


def claim_id(document_id: str, q: QuoteRef, length: int = 9) -> str:
    """Stable across scans for the same quote of the same document. Numbering claims in order would shift
    every later id when one document gains or loses a claim, so every topic's summary and comparison would
    look new and be paid for again; with these ids only the topics a changed document touches are."""
    digest = hashlib.sha256(f"{document_id}:{q.ordinal}:{q.start}:{q.end}".encode()).hexdigest()
    return "K" + digest[: length - 1]


# --- landscape ------------------------------------------------------------------------------------


def _claim_lines(claims: Sequence[Claim], names: dict[str, str]) -> str:
    """Claims as later roles read them: the masked forms when masking is on, never the restored text."""
    return "\n".join(
        f'<claim id="{c.id}" document="{_attr(sent_name(names, c.document_id))}">\n'
        f"statement: {c.sent_statement if c.sent_statement is not None else c.statement}\n"
        f"quote: {c.quote.sent if c.quote.sent is not None else c.quote.text}\n</claim>"
        for c in claims
    )


def summarise_topic(
    call: Caller, topic: str, claims: Sequence[Claim], names: dict[str, str], counters: Counters
) -> list[TopicStatement]:
    pr = prompt(Role.SUMMARIZE)
    content = f"Topic: {TOPICS[topic]}\n\n{_claim_lines(claims, names)}"
    meta = {
        "topic": topic,
        "claims": {c.id: {"document": names[c.document_id], "quote": c.quote.text} for c in claims},
    }
    try:
        out = call(pr, content, meta)
    except LlmError:
        counters.failed_calls += 1
        counters.notes.append(f"landscape failed for {topic}")
        return []
    except MaskingRefused:
        counters.masking_refused += 1
        counters.notes.append(f"landscape refused by the masking guard for {topic}")
        return []
    sent = {c.id for c in claims}
    statements = []
    for st in out.get("statements", []):
        ids = tuple(dict.fromkeys(i for i in st["claim_ids"] if i in sent))
        counters.dropped_ids += len(st["claim_ids"]) - len(ids)
        if ids and st["text"].strip():
            statements.append(TopicStatement(topic, restore_text(call, st["text"].strip(), content, counters), ids))
    return statements


def build_landscape(
    call: Caller, claims: Sequence[Claim], names: dict[str, str], counters: Counters, workers: int
) -> list[TopicStatement]:
    by_topic: dict[str, list[Claim]] = {}
    for c in claims:
        if c.topic in TOPICS:
            by_topic.setdefault(c.topic, []).append(c)
    topics = [t for t in TOPICS if t in by_topic]
    results = run_parallel(topics, lambda t: summarise_topic(call, t, by_topic[t], names, counters), workers)
    return [s for group in results for s in group]


# --- contradictions -------------------------------------------------------------------------------


def contradiction_id(a: QuoteRef, b: QuoteRef) -> str:
    """Stable across scans for the same two passages, so auditor decisions stay attached. The topic is not
    part of it: the same two passages found under two topics are one contradiction."""
    ends = sorted([f"{a.document_id}:{a.ordinal}", f"{b.document_id}:{b.ordinal}"])
    return "C-" + hashlib.sha256(f"{ends[0]}|{ends[1]}".encode()).hexdigest()[:6]


def compare_topic(
    call: Caller,
    topic: str,
    claims: Sequence[Claim],
    names: dict[str, str],
    group_of: dict[str, str],
    scope: Sequence[ScopeItem],
    counters: Counters,
) -> list[FoundContradiction]:
    pr = prompt(Role.COMPARE)
    # With masking, requirement keys (an own standard's key carries its name) go out as short aliases.
    alias = {f"R{i + 1}": s.key for i, s in enumerate(scope)} if _masking(call) else {s.key: s.key for s in scope}
    back = {v: k for k, v in alias.items()}
    reqs = "\n".join(f"- {back[s.key]}: {s.out_short} {s.out_req.clause} {s.out_req.label}" for s in scope)
    content = f"Topic: {topic_label(topic)}\n\nRequirements in scope:\n{reqs}\n\n{_claim_lines(claims, names)}"
    meta = {
        "topic": topic,
        "claims": {c.id: {"document": names[c.document_id], "quote": c.quote.text} for c in claims},
        "aliases": back,
    }
    try:
        out = call(pr, content, meta)
    except LlmError:
        counters.failed_calls += 1
        counters.notes.append(f"comparison failed for {topic}")
        return []
    except MaskingRefused:
        counters.masking_refused += 1
        counters.notes.append(f"comparison refused by the masking guard for {topic}")
        return []
    by_id = {c.id: c for c in claims}
    keys = set(alias)
    found: dict[str, FoundContradiction] = {}
    for pair in out.get("pairs", []):
        a, b = by_id.get(pair["claim_a"]), by_id.get(pair["claim_b"])
        if a is None or b is None:
            counters.dropped_ids += 1
            continue
        if a.document_id == b.document_id:
            continue
        ga, gb = group_of.get(a.document_id), group_of.get(b.document_id)
        if ga is not None and ga == gb:  # versions of one document: shown as differences in the group
            continue
        cid = contradiction_id(a.quote, b.quote)
        if cid in found:
            continue
        linked = tuple(alias[k] for k in dict.fromkeys(pair["requirement_keys"]) if k in keys)
        explanation = restore_text(call, pair["explanation"].strip(), content, counters)
        found[cid] = FoundContradiction(cid, topic, a.id, b.id, explanation, linked)
    return list(found.values())


def find_contradictions(
    call: Caller,
    claims: Sequence[Claim],
    names: dict[str, str],
    group_of: dict[str, str],
    scope: Sequence[ScopeItem],
    counters: Counters,
    workers: int,
) -> list[FoundContradiction]:
    """Per topic, a claim also under its second topic, and once more over the claims that fit no topic
    (`OTHER`). Two documents that set different values for one rule are often labelled differently by the
    claims step (a log retention period under logging in one, under retention in the other), and a claim
    left as "other" was never compared at all (evaluation of 25 December 2026)."""
    by_topic: dict[str, list[Claim]] = {}
    for c in claims:
        by_topic.setdefault(c.topic if c.topic in TOPICS else OTHER, []).append(c)
        if c.also is not None:
            by_topic.setdefault(c.also, []).append(c)
    topics = [t for t in [*TOPICS, OTHER] if len({c.document_id for c in by_topic.get(t, [])}) >= 2]
    results = run_parallel(
        topics, lambda t: compare_topic(call, t, by_topic[t], names, group_of, scope, counters), workers
    )
    by_id = {c.id: c for c in claims}
    unique: dict[str, FoundContradiction] = {}
    sides: set[tuple[str, str]] = set()  # (claim id, the other side's document) already listed
    pairs: set[tuple[str, frozenset[str]]] = set()  # (topic, the two documents) already listed
    # Topic order, then a pair linked to a requirement before one that is not, then by id: the same
    # contradictions give the same list, and when two listings are one conflict the linked one stays.
    for group in results:
        for found in sorted(group, key=lambda f: (not f.requirement_keys, f.id)):
            if found.id in unique:  # the same two passages under a second topic
                continue
            a, b = by_id[found.claim_a], by_id[found.claim_b]
            # One conflict is listed once: one claim against two passages of the same other document (a
            # deletion promise against both the production and the backup period of one procedure), or
            # two documents that conflict on one topic, found through more than one pair of claims. Not in
            # the group of claims that fit no topic: it mixes subjects, so two pairs there are two conflicts.
            # Found under a second topic while both claims share their own topic: list it under that one,
            # which has a landscape entry.
            if a.topic == b.topic and a.topic in TOPICS and found.topic != a.topic:
                found = replace(found, topic=a.topic)
            ends = {(a.id, b.document_id), (b.id, a.document_id)}
            pair = (found.topic, frozenset({a.document_id, b.document_id}))
            if ends & sides or (found.topic != OTHER and pair in pairs):
                continue
            unique[found.id] = found
            sides |= ends
            pairs.add(pair)
    return list(unique.values())


# --- triage ---------------------------------------------------------------------------------------

_WORD = re.compile(r"[a-zà-ÿ0-9]{4,}", re.IGNORECASE)


@lru_cache(maxsize=16_384)
def _words(text: str) -> tuple[str, ...]:
    """A passage's search words, split once: every requirement scores every passage (real-size sets
    have thousands of passages, and the budget estimate runs the same selection). Words are interned,
    so the cache holds pointers: about 8 MB for the 10,000 passages of 1,000 documents."""
    return tuple(sys.intern(w) for w in _WORD.findall(text.lower()))


def candidates(
    item: ScopeItem, docs: Sequence[DocInput], limit: int, index: Bm25Index | None = None
) -> tuple[list[PassageRef], int]:
    """All passages when they fit; otherwise the best matches on our search terms and label (recorded), by
    a raw count of query words, or by BM25 when a pre-filter index is given (`TRIAGE_PREFILTER=bm25`)."""
    every = [p for d in docs for p in d.passages]
    if len(every) <= limit:
        return every, len(every)
    if index is not None:
        return index.top(item, limit), len(every)
    terms = {w.lower() for t in [*item.req.search_terms, item.req.label] for w in _WORD.findall(t)}
    scored = sorted(range(len(every)), key=lambda i: -sum(1 for w in _words(every[i].text) if w in terms))
    keep = sorted(scored[:limit])
    return [every[i] for i in keep], len(every)


# Selection reads the candidates in parts of about this many characters, so each call stays well under
# the price step of the cheaper model (prompts over 100,000 tokens cost five times as much; Dutch text
# with its markup runs at about 2.2 characters per token).
SELECT_CHUNK_CHARS = 120_000


def _passages_body(ids: dict[str, PassageRef], names: dict[str, str]) -> str:
    by_doc: dict[str, list[str]] = {}
    for pid, p in ids.items():
        by_doc.setdefault(p.document_id, []).append(pid)
    return "\n".join(
        f'<document name="{_attr(sent_name(names, d))}">\n'
        + "\n".join(passage_block(pid, ids[pid]) for pid in pids)
        + "\n</document>"
        for d, pids in by_doc.items()
    )


def _chunks(picked: Sequence[PassageRef], max_chars: int) -> list[list[PassageRef]]:
    """Split the candidates into parts by document, each document always in the same part: a part is
    picked by a hash of the document id, so a changed document changes only its own part and every other
    part is answered from the cache on a rescan. The number of parts follows the total size."""
    size = sum(len(p.text) for p in picked)
    n = max(1, -(-size // max_chars))
    out: list[list[PassageRef]] = [[] for _ in range(n)]
    for p in picked:
        out[int(hashlib.sha256(p.document_id.encode()).hexdigest()[:8], 16) % n].append(p)
    return [part for part in out if part]


def select_passages(
    call: Caller,
    item: ScopeItem,
    picked: Sequence[PassageRef],
    names: dict[str, str],
    keep: int,
    counters: Counters,
    trace: dict[str, Any] | None = None,
    shared: bool = False,
) -> list[PassageRef]:
    """The select role reads every candidate and keeps the passages an assessor needs, at most `keep`, so
    the larger model judges a short list instead of hundreds of passages. Candidates are read in parts
    (`_chunks`); the parts' picks are merged round-robin, most important first. When a part fails, its
    first candidates are kept instead, so nothing is lost silently. A part refused by the masking guard is
    not replaced by its first candidates: `MaskingRefused` goes up to the requirement.

    The documents come before the requirement, so that with `shared` (every requirement has these same
    candidates) the calls of a scan start alike and the provider reads the documents from its prompt cache.
    Candidates cut per requirement differ, and marking those would only add the price of a cache write."""
    pr = prompt(Role.SELECT)
    r = item.out_req
    header = f"Requirement: {item.out_short} {r.clause}, {r.label}\n{r.question_heading}: {r.question}\n"
    picks: list[list[PassageRef]] = []
    parts_trace: list[dict[str, Any]] = []
    for part in _chunks(picked, SELECT_CHUNK_CHARS):
        ids = {f"p{i + 1}": p for i, p in enumerate(part)}
        meta = {
            "requirement": item.key,
            "passages": {pid: {"document": names[p.document_id], "text": p.text} for pid, p in ids.items()},
            "masks": _masks(ids),
        }
        entry: dict[str, Any] = {
            "chars": sum(len(p.text) for p in part),
            "keys": [passage_key(p) for p in part],
            "failed": False,
        }
        parts_trace.append(entry)
        try:
            body = _passages_body(ids, names) + "\n\n"
            out = call(pr, body + header, meta, shared=len(body) if shared else 0)
        except BudgetExhausted:
            raise
        except LlmError:
            counters.failed_calls += 1
            picks.append(list(part)[:keep])
            entry["failed"] = True
            entry["picks"] = [passage_key(p) for p in picks[-1]]
            continue
        chosen = [ids[i] for i in dict.fromkeys(out["passage_ids"]) if i in ids]
        counters.dropped_ids += len(set(out["passage_ids"])) - len(chosen)
        picks.append(chosen)
        entry["picks"] = [passage_key(p) for p in chosen]
    if trace is not None:
        trace.setdefault("parts", []).extend(parts_trace)
    merged: list[PassageRef] = []
    for rank in range(max((len(x) for x in picks), default=0)):
        merged += [x[rank] for x in picks if rank < len(x)]
    kept = set(map(id, merged[:keep]))
    return [p for p in picked if id(p) in kept]  # back in document order


def passage_key(p: PassageRef) -> str:
    """A passage by its document and its exact text: the same text in another document is another passage."""
    return hashlib.sha256(f"{p.document_id}\x00{p.text}".encode()).hexdigest()[:20]


def select_with_memory(
    call: Caller,
    item: ScopeItem,
    picked: Sequence[PassageRef],
    names: dict[str, str],
    keep: int,
    counters: Counters,
    memory: SelectionMemory | None,
    trace: dict[str, Any] | None = None,
    shared: bool = False,
) -> list[PassageRef]:
    """Selection that remembers. A passage the select role has judged before, with the same text in the
    same document, keeps that judgement; only new or changed passages are read again. When nothing new
    is among the candidates there is no call at all, and triage gets exactly the passages it got before,
    so its answer comes from the cache. A rescan after a fix pays for the changed passages, not for a new
    look at every requirement (a model choosing again would choose a little differently each time, and
    every such difference would send the requirement to the larger model again)."""
    key = (
        f"{item.key}|{prompt(Role.SELECT).version}|"
        + hashlib.sha256(repr(sorted(item.req.for_model().items())).encode()).hexdigest()[:12]
    )
    seen = memory.get(key) if memory is not None else None
    chosen: list[PassageRef] | None = None
    if seen:
        keys = {id(p): passage_key(p) for p in picked}
        new = [p for p in picked if keys[id(p)] not in seen]
        kept = [p for p in picked if seen.get(keys[id(p)])]
        fresh = select_passages(call, item, new, names, keep, counters, trace, shared) if new else []
        if trace is not None:
            trace["memory"] = True
        if len(kept) + len(fresh) <= keep:
            ids = {id(p) for p in kept + fresh}
            chosen = [p for p in picked if id(p) in ids]
    if chosen is None:  # first time, or too many kept together: choose again from every candidate
        if trace is not None:
            trace.pop("parts", None)
            trace["memory"] = False
        chosen = select_passages(call, item, picked, names, keep, counters, trace, shared)
    if memory is not None:
        ids = {id(p) for p in chosen}
        memory.put(key, {passage_key(p): id(p) in ids for p in picked})
    return chosen


def triage_requirement(
    call: Caller,
    item: ScopeItem,
    docs: Sequence[DocInput],
    names: dict[str, str],
    searched: int,
    unreadable: int,
    limit: int,
    counters: Counters,
    select_keep: int = 0,
    memory: SelectionMemory | None = None,
    index: Bm25Index | None = None,
) -> Proposal:
    pr = prompt(Role.TRIAGE)
    picked, total = candidates(item, docs, limit, index)
    # The passages after each step, by key (no text): recall is computed from these (add-passage-recall).
    trace: dict[str, Any] = {"total": total, "candidates": [passage_key(p) for p in picked]}
    if select_keep and len(picked) > select_keep:
        try:
            every = len(picked) == total  # nothing cut: the same candidates for every requirement
            picked = select_with_memory(call, item, picked, names, select_keep, counters, memory, trace, every)
        except MaskingRefused:
            counters.masking_refused += 1
            return Proposal(
                item.key, State.NOT_ASSESSED, "masking_refused", Basis.ABSENCE, MASKING_REFUSED_TEXT, (), total, 0,
                trace=trace,
            )  # fmt: skip
        trace["selected"] = [passage_key(p) for p in picked]
    ids = {f"p{i + 1}": p for i, p in enumerate(picked)}
    r = item.out_req
    header = (
        f"Requirement: {item.out_short} {r.clause}, {r.label}\n"
        f"{r.question_heading}: {r.question}\n"
        f"Documented information required by the standard: {'yes' if r.documented_information_required else 'no'}\n"
        f"Documents searched: {searched}; documents that could not be read: {unreadable}\n"
    )
    body = _passages_body(ids, names) if ids else "(no passage was selected as relevant)"
    meta = {
        "requirement": item.key,
        "passages": {pid: {"document": names[p.document_id], "text": p.text} for pid, p in ids.items()},
        "masks": _masks(ids),
    }
    content = header + "\n" + body
    try:
        out = call(pr, content, meta)
    except BudgetExhausted:
        raise
    except LlmError:
        counters.failed_calls += 1
        return Proposal(
            item.key, State.NOT_ASSESSED, "failed", Basis.ABSENCE, FAILED_TEXT, (), total, len(picked), trace=trace
        )
    except MaskingRefused:
        counters.masking_refused += 1
        return Proposal(
            item.key, State.NOT_ASSESSED, "masking_refused", Basis.ABSENCE, MASKING_REFUSED_TEXT, (), total, 0,
            trace=trace,
        )  # fmt: skip
    before = counters.dropped_quotes + counters.dropped_ids
    quotes: list[QuoteRef] = []
    for q in out["quotes"]:
        v = _check_quote(ids, q["passage_id"], q["quote_text"], counters)
        if v is not None and v not in quotes:
            quotes.append(v)
    dropped = counters.dropped_quotes + counters.dropped_ids - before
    raw = out["rationale"].strip()
    if _masking(call):
        restored = {
            **out,
            "rationale": restore_text(call, out["rationale"], content, counters),
            "quotes": [
                {**q, "quote_text": restore_text(call, q["quote_text"], content, counters)} for q in out["quotes"]
            ],
        }
        prop = apply_triage_rules(item, restored, tuple(quotes), dropped, total, len(picked))
        return replace(prop, sent_rationale=confine_text(call, raw, content), trace=trace)
    return replace(apply_triage_rules(item, out, tuple(quotes), dropped, total, len(picked)), trace=trace)


def apply_triage_rules(
    item: ScopeItem, out: dict[str, Any], quotes: tuple[QuoteRef, ...], dropped: int, candidates_n: int, sent: int
) -> Proposal:
    state, basis = State(out["state"]), Basis(out["basis"])
    rationale = out["rationale"].strip()
    # Absence alone is not a nonconformity unless the standard requires documented information (ADR 0006).
    # A document saying it is not done ("restores are not recorded") is evidence: the prompt has the model
    # quote it with basis "quote", so it is not caught here (triage-4).
    if state in (State.MINOR, State.MAJOR) and basis is Basis.ABSENCE and not item.req.documented_information_required:
        state = State.UNCLEAR_INTERVIEW
    # No supported finding without a verified quote.
    needs_quote = state is State.CONFORM or (state in (State.MINOR, State.MAJOR) and basis is Basis.QUOTE)
    if needs_quote and not quotes:
        return Proposal(
            item.key, State.NOT_ASSESSED, "quote_unverified", basis, NO_QUOTE_TEXT, (), candidates_n, sent, dropped, out
        )
    return Proposal(item.key, state, None, basis, rationale, quotes, candidates_n, sent, dropped)


# --- preparation ----------------------------------------------------------------------------------

ROLE_LIST = "\n".join(f"- {k}: {v}" for k, v in ROLES.items())


def prepare_requirement(
    call: Caller, item: ScopeItem, proposal: Proposal, names: dict[str, str], counters: Counters
) -> ActionProposal | None:
    pr = prompt(Role.PREPARE)
    r = item.out_req
    quotes = "\n".join(
        f'<quote document="{_attr(sent_name(names, q.document_id))}">{q.sent if q.sent is not None else q.text}</quote>'
        for q in proposal.quotes
    )
    rationale = proposal.sent_rationale if proposal.sent_rationale is not None else proposal.rationale
    # A customer's own standard: the action and the interview questions are shown to every member, also the
    # roles the owner has not opened the norm text to, so this request carries number and title only, never
    # the text (docs/reference/own-standards.md). Starter packs send our own question.
    asked = "" if isinstance(r, OwnRequirement) else f"{r.question_heading}: {r.question}\n"
    content = (
        f"Requirement: {item.out_short} {r.clause}, {r.label}\n{asked}"
        f"Proposed state: {proposal.state}\nBasis: {proposal.basis}\nRationale: {rationale}\n\n"
        f"Roles:\n{ROLE_LIST}\n\nQuotes:\n{quotes or '(none)'}"
    )
    try:
        out = call(pr, content, {"requirement": item.key, "state": str(proposal.state)})
    except BudgetExhausted:
        raise
    except LlmError:
        counters.failed_calls += 1
        return None
    except MaskingRefused:
        counters.masking_refused += 1
        return None
    questions = tuple(
        (q["role"], restore_text(call, q["text"].strip(), content, counters))
        for q in out["questions"]
        if q["text"].strip()
    )
    return ActionProposal(item.key, restore_text(call, out["action"].strip(), content, counters), questions)
