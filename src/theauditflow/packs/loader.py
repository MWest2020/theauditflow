"""Norm pack loader and lint (ADR 0007): clause numbers and our own words; no field for standard text."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

DEMO_PACK_ID = "iso27001-2022-demo"


class PackRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    clause: str = Field(min_length=1, max_length=12)
    label: str = Field(min_length=3, max_length=80)
    question: str = Field(min_length=10, max_length=300)
    documented_information_required: bool
    search_terms: list[str] = Field(default_factory=list)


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
    subset_note: str
    licence: str
    reviewer: Reviewer
    requirements: list[PackRequirement] = Field(min_length=1)

    def by_clause(self) -> dict[str, PackRequirement]:
        return {r.clause: r for r in self.requirements}


class PackError(Exception):
    pass


def load_pack(directory: Path, pack_id: str = DEMO_PACK_ID) -> Pack:
    path = directory / pack_id / "pack.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    try:
        pack = Pack.model_validate(raw)
    except Exception as exc:
        raise PackError(f"{path}: {exc}") from exc
    clauses = [r.clause for r in pack.requirements]
    if len(set(clauses)) != len(clauses):
        raise PackError(f"{path}: duplicate clause numbers")
    return pack
