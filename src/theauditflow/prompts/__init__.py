"""Prompt templates and output schemas, versioned (design: claims, landscape, contradictions, triage, prepare).

Each template is a file in this package whose first line names its version (`<!-- version: claims-1 -->`).
`versions.lock` holds a fingerprint of every template with its schema; a test fails when a template or
schema changes without a new version, because cached answers and the evaluation report are keyed by it.
Document text never goes into a template: it is passed as the user message, marked as data.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from functools import cache
from importlib import resources
from typing import Any

from theauditflow.analysis.topics import ROLES, TOPICS
from theauditflow.llm.port import Role

QUOTE = {"type": "string", "maxLength": 600}
PASSAGE_ID = {"type": "string", "maxLength": 20}

SCHEMAS: dict[Role, dict[str, Any]] = {
    Role.CLAIMS: {
        "type": "object",
        "additionalProperties": False,
        "required": ["claims"],
        "properties": {
            "claims": {
                "type": "array",
                "maxItems": 40,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["topic", "statement", "passage_id", "quote_text"],
                    "properties": {
                        "topic": {"type": "string", "enum": [*TOPICS, "other"]},
                        "also_topic": {"type": "string", "enum": [*TOPICS, "none"]},
                        "statement": {"type": "string", "maxLength": 300},
                        "passage_id": PASSAGE_ID,
                        "quote_text": QUOTE,
                    },
                },
            }
        },
    },
    Role.SUMMARIZE: {
        "type": "object",
        "additionalProperties": False,
        "required": ["statements"],
        "properties": {
            "statements": {
                "type": "array",
                "minItems": 1,
                "maxItems": 5,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["text", "claim_ids"],
                    "properties": {
                        "text": {"type": "string", "maxLength": 400},
                        "claim_ids": {"type": "array", "minItems": 1, "maxItems": 12, "items": PASSAGE_ID},
                    },
                },
            }
        },
    },
    Role.COMPARE: {
        "type": "object",
        "additionalProperties": False,
        "required": ["pairs"],
        "properties": {
            "pairs": {
                "type": "array",
                "maxItems": 10,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["claim_a", "claim_b", "explanation", "requirement_keys"],
                    "properties": {
                        "claim_a": PASSAGE_ID,
                        "claim_b": PASSAGE_ID,
                        "explanation": {"type": "string", "maxLength": 400},
                        "requirement_keys": {
                            "type": "array",
                            "maxItems": 6,
                            "items": {"type": "string", "maxLength": 40},
                        },
                    },
                },
            }
        },
    },
    Role.TRIAGE: {
        "type": "object",
        "additionalProperties": False,
        "required": ["state", "basis", "rationale", "quotes"],
        "properties": {
            "state": {"type": "string", "enum": ["conform", "minor", "major", "unclear_interview"]},
            "basis": {"type": "string", "enum": ["quote", "absence"]},
            "rationale": {"type": "string", "maxLength": 600},
            "quotes": {
                "type": "array",
                "maxItems": 3,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["passage_id", "quote_text"],
                    "properties": {"passage_id": PASSAGE_ID, "quote_text": QUOTE},
                },
            },
        },
    },
    Role.SELECT: {
        "type": "object",
        "additionalProperties": False,
        "required": ["passage_ids"],
        "properties": {"passage_ids": {"type": "array", "maxItems": 24, "items": PASSAGE_ID}},
    },
    Role.PREPARE: {
        "type": "object",
        "additionalProperties": False,
        "required": ["action", "questions"],
        "properties": {
            "action": {"type": "string", "maxLength": 300},
            "questions": {
                "type": "array",
                "maxItems": 3,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["role", "text"],
                    "properties": {
                        "role": {"type": "string", "enum": list(ROLES)},
                        "text": {"type": "string", "maxLength": 300},
                    },
                },
            },
        },
    },
}

_VERSION = re.compile(r"^<!-- version: ([a-z]+-\d+) -->\n")


@dataclass(frozen=True)
class Prompt:
    role: Role
    version: str
    system: str
    schema: dict[str, Any]

    def fingerprint(self) -> str:
        body = json.dumps([self.system, self.schema], sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


@cache
def prompt(role: Role) -> Prompt:
    text = (resources.files("theauditflow.prompts") / f"{role}.md").read_text(encoding="utf-8")
    m = _VERSION.match(text)
    if not m or not m[1].startswith(f"{role}-"):
        raise ValueError(f"prompt {role}.md has no version line for {role}")
    return Prompt(role=role, version=m[1], system=text[m.end() :].strip(), schema=SCHEMAS[role])


def all_prompts() -> list[Prompt]:
    return [prompt(r) for r in Role]


def versions() -> dict[str, str]:
    return {str(p.role): p.version for p in all_prompts()}


def lock_text() -> str:
    return "".join(f"{p.version} {p.fingerprint()}\n" for p in all_prompts())
