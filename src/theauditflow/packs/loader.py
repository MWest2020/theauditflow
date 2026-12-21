"""Norm pack loader and lint (ADR 0007): clause numbers and our own words; no field for standard text.

A pack lists every requirement of one standard, in our own words. An audit takes a scope: a subset
of a pack's clauses. The subset, not the pack, says how much of the standard was looked at.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

PACK_IDS = ("iso27001-2022", "iso9001-2015")


class PackRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    clause: str = Field(min_length=1, max_length=12)
    # Section of the standard, in our own words (for grouping on screen).
    theme: str = Field(min_length=3, max_length=60)
    label: str = Field(min_length=3, max_length=80)
    question: str = Field(min_length=10, max_length=300)
    documented_information_required: bool
    search_terms: list[str] = Field(default_factory=list)

    def for_model(self) -> dict[str, str | bool]:
        """The only pack content a model request may carry: number, our label, our question, the flag."""
        return {
            "clause": self.clause,
            "label": self.label,
            "question": self.question,
            "documented_information_required": self.documented_information_required,
        }


class Reviewer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = Field(min_length=1)
    checked_against_licensed_copy: bool
    note: str = ""


class Pack(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    version: str
    standard: str
    # Short name for tight places on screen, e.g. "ISO 27001".
    short_name: str = Field(min_length=3, max_length=20)
    licence: str
    reviewer: Reviewer
    requirements: list[PackRequirement] = Field(min_length=1)

    def by_clause(self) -> dict[str, PackRequirement]:
        return {r.clause: r for r in self.requirements}


class PackError(Exception):
    pass


def load_pack(directory: Path, pack_id: str) -> Pack:
    path = directory / pack_id / "pack.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    try:
        pack = Pack.model_validate(raw)
    except Exception as exc:
        raise PackError(f"{path}: {exc}") from exc
    if pack.id != pack_id:
        raise PackError(f"{path}: id {pack.id!r} does not match its directory")
    clauses = [r.clause for r in pack.requirements]
    if len(set(clauses)) != len(clauses):
        raise PackError(f"{path}: duplicate clause numbers")
    problems = [f"{r.clause}: {p}" for r in pack.requirements for p in phrasing_problems(r)]
    if problems:
        raise PackError(f"{path}: not in our own words: {'; '.join(problems)}")
    return pack


# Wording that marks requirement text copied from a standard rather than our own question (ADR 0007).
_NORMATIVE = re.compile(r"\bshall\b", re.IGNORECASE)


def phrasing_problems(r: PackRequirement) -> list[str]:
    """Our labels are short names and our questions are questions; normative 'shall' sentences are refused."""
    out: list[str] = []
    if not r.question.rstrip().endswith("?"):
        out.append("question is not phrased as a question")
    for field, text in (("label", r.label), ("question", r.question), ("theme", r.theme)):
        if _NORMATIVE.search(text):
            out.append(f"{field} uses normative wording")
    if r.label.rstrip().endswith("."):
        out.append("label is a sentence, not a short name")
    return out


def load_packs(directory: Path, pack_ids: tuple[str, ...] = PACK_IDS) -> dict[str, Pack]:
    return {p: load_pack(directory, p) for p in pack_ids}
