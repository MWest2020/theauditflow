"""Masking a scan's inputs once, before any model call (ADR 0014): every passage and its label (a heading
path from the document), every document name, and
the label and text of each requirement in scope (a customer's own standard is customer text; our own
questions go through the dictionary and patterns too, so a request is built from masked forms only)."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any

from theauditflow.analysis import pipeline as pl
from theauditflow.analysis.topics import ROLES, TOPICS
from theauditflow.config import Settings
from theauditflow.db import Database
from theauditflow.masking import patterns
from theauditflow.masking.detector import Detector, DownDetector, MaskingUnavailable, OpenAnonymiserDetector
from theauditflow.masking.dictionary import DictEntry, Dictionary
from theauditflow.masking.mask import Masker
from theauditflow.masking.never_defaults import VERSION as NEVER_VERSION
from theauditflow.masking.placeholders import workspace_key
from theauditflow.masking.store import Entry, detect, dictionary_of, never_of
from theauditflow.packs.loader import OwnRequirement


def detector_from_settings(settings: Settings) -> Detector:
    if not settings.masking_ner_url:
        return DownDetector()
    return OpenAnonymiserDetector(
        settings.masking_ner_url, settings.masking_ner_timeout_s, settings.masking_ner_language
    )


def key_for(settings: Settings, ws: uuid.UUID) -> bytes:
    if settings.masking_secret is None:
        raise MaskingUnavailable("no masking secret configured (MASKING_SECRET)")
    return workspace_key(settings.masking_secret.get_secret_value().encode(), str(ws))


def available(settings: Settings) -> bool:
    """Whether this instance can mask at all: a secret for the keys and a recogniser."""
    return settings.masking_secret is not None and bool(settings.masking_ner_url)


# Our own text that requests carry around the document text. A dictionary term found in it would make the
# guard refuse every request, so such a term is refused when it is entered.
SCAFFOLD = "\n".join(
    [
        *(f"- {k}: {v}" for k, v in TOPICS.items()),
        *(f"- {k}: {v}" for k, v in ROLES.items()),
        "Topics: Topic: Requirement: Requirements in scope: Documented information required by the standard: yes no",
        "Documents searched: documents that could not be read: Proposed state: Basis: Rationale: Roles: Quotes:",
        "(no passage was selected as relevant) (none) document name passage id anchor claim statement quote",
    ]
)


def scaffold_hit(entry: DictEntry) -> bool:
    return bool(Dictionary([entry]).find(SCAFFOLD))


@dataclass
class Masked:
    primaries: list[pl.DocInput]
    names: pl.Names
    scope: list[pl.ScopeItem]
    masker: Masker
    report: dict[str, Any]


def mask_inputs(
    db: Database,
    ws: uuid.UUID,
    key: bytes,
    found_entries: Sequence[Entry],
    detector: Detector,
    primaries: Sequence[pl.DocInput],
    names: dict[str, str],
    scope: Sequence[pl.ScopeItem],
    step: Callable[[int, int], None] | None = None,
) -> Masked:
    """Raises MaskingUnavailable (recogniser down, a bad offset) or MaskingCollision, before any call."""
    masker = Masker(key, dictionary_of(found_entries), never_of(found_entries), detector.version)
    total = sum(len(d.passages) for d in primaries)
    done = 0
    docs: list[pl.DocInput] = []
    for d in primaries:
        ps = []
        for p in d.passages:
            mt = masker.mask(p.text, detect(db, ws, detector, p.text), document=d.id)
            label = masker.mask(p.label, detect(db, ws, detector, p.label)).masked if p.label else p.label
            ps.append(replace(p, mask=mt, sent_label=label))
            done += 1
            if step is not None and (done % 10 == 0 or done == total):
                step(done, total)
        docs.append(replace(d, passages=tuple(ps)))
    sent_names = {did: masker.mask(n, detect(db, ws, detector, n)).masked for did, n in names.items()}
    items: list[pl.ScopeItem] = []
    for item in scope:
        r = item.req
        if isinstance(r, OwnRequirement):  # customer text: every layer
            label = masker.mask(r.label, detect(db, ws, detector, r.label)).masked
            question = masker.mask(r.question, detect(db, ws, detector, r.question)).masked
            short = masker.mask(item.standard_short, detect(db, ws, detector, item.standard_short)).masked
            clause = masker.mask(r.clause, detect(db, ws, detector, r.clause)).masked
        else:  # our own text: dictionary and patterns only
            label, question = masker.mask(r.label).masked, masker.mask(r.question).masked
            short, clause = masker.mask(item.standard_short).masked, masker.mask(r.clause).masked
        changed = (label, question, clause) != (r.label, r.question, r.clause)
        sent = r.model_copy(update={"label": label, "question": question, "clause": clause}) if changed else r
        items.append(
            replace(
                item, sent_req=None if sent is r else sent, sent_short=None if short == item.standard_short else short
            )
        )
    report: dict[str, Any] = {
        "enabled": True,
        "versions": {"patterns": patterns.VERSION, "recogniser": detector.version, "never_defaults": NEVER_VERSION},
        "entries": [e.id for e in found_entries],
    }
    return Masked(docs, pl.Names(dict(names), sent_names), items, masker, report)
