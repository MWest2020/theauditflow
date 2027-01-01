"""Norm pack loader and lint (ADR 0007): clause numbers and our own words; no field for standard text.

A pack lists every requirement of one standard or framework, in our own words. Any standard can be a
pack: every directory under the pack directory that holds a `pack.yaml` is loaded and linted, so a
third standard is one more directory, not a code change. An audit takes a scope: a subset of a pack's
clauses. The subset, not the pack, says how much of the standard was looked at.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

PACK_IDS = ("iso27001-2022", "iso9001-2015")  # the packs the demo scope uses; others are found on disk
_PACK_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,47}$")
# Ids of a workspace's own standards start with this; no pack on disk may use it (own_standards.py).
OWN_PREFIX = "own-"


class PackRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    clause: str = Field(min_length=1, max_length=12)
    # Section of the standard, in our own words (for grouping on screen).
    theme: str = Field(min_length=3, max_length=60)
    label: str = Field(min_length=3, max_length=80)
    question: str = Field(min_length=10, max_length=300)
    documented_information_required: bool
    search_terms: list[str] = Field(default_factory=list)

    @property
    def question_heading(self) -> str:
        """How the question is introduced to the model; a customer's own standard sends its own text."""
        return "Question"

    def for_model(self) -> dict[str, str | bool]:
        """The only pack content a model request may carry: number, our label, our question, the flag."""
        return {
            "clause": self.clause,
            "label": self.label,
            "question": self.question,
            "documented_information_required": self.documented_information_required,
        }


class OwnRequirement(PackRequirement):
    """A requirement of a customer's own standard, imported into their workspace (own_standards.py).

    `question` holds the customer's own requirement text from the norm document they hold a licence
    for, as they reviewed it; it never leaves their workspace and is never part of a shared pack."""

    clause: str = Field(min_length=1, max_length=24)
    label: str = Field(min_length=3, max_length=80)
    question: str = Field(min_length=10, max_length=4000)

    @property
    def question_heading(self) -> str:
        return "Requirement text (the organisation's own standard)"


class Reviewer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = Field(min_length=1)
    checked_against_licensed_copy: bool
    note: str = ""


class LicenceCheck(BaseModel):
    """What the framework's own licence allows (issue #56): A the full text may be used, B our own words
    only, C permission first, `pending` not yet known. `verified` is true only once the licence terms
    themselves were read; `source` is where."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    group: Literal["A", "B", "C", "pending"]
    verified: bool
    source: str = ""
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
    licence_check: LicenceCheck | None = None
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
    if pack.id.startswith(OWN_PREFIX):
        raise PackError(f"{path}: ids starting with {OWN_PREFIX!r} are kept for a workspace's own standards")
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


def discover_pack_ids(directory: Path) -> tuple[str, ...]:
    """Every pack on disk: a directory with a `pack.yaml`, named like a pack id, in name order."""
    return tuple(
        sorted(
            d.name for d in directory.iterdir() if d.is_dir() and (d / "pack.yaml").is_file() and _PACK_ID.match(d.name)
        )
    )


def load_packs(directory: Path, pack_ids: tuple[str, ...] | None = None) -> dict[str, Pack]:
    """The given packs, or every pack on disk. A pack that does not pass the lint stops the load."""
    return {p: load_pack(directory, p) for p in (pack_ids if pack_ids is not None else discover_pack_ids(directory))}


def check_pack_file(path: Path) -> tuple[Pack | None, list[str]]:
    """Lint one pack file before it is added (`theauditflow pack check`). Returns the pack and problems."""
    directory = path.parent
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return None, [f"cannot read {path}: {exc}"]
    pack_id = str(raw.get("id", "")) if isinstance(raw, dict) else ""
    problems = []
    if not _PACK_ID.match(pack_id):
        problems.append(f"id {pack_id!r} must be 2-48 lowercase letters, digits and hyphens")
    if directory.name != pack_id:
        problems.append(f"the file must live in a directory named after its id: {pack_id}/pack.yaml")
    if problems:
        return None, problems
    try:
        return load_pack(directory.parent, pack_id), []
    except PackError as exc:
        return None, [str(exc)]
