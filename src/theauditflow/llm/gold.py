"""Fake provider that answers from the gold set (`eval/demo/sample.yaml`), for CI and the cluster demo.

Deterministic and offline. It reads the structured `meta` of a request (never the prompt) and returns
what the hand-written answers say for that document, topic or requirement, with passage and claim ids
taken from the request. Everything after the answer runs as for a real provider: quote verification,
triage rules, priority, actions. A run with this provider proves the pipeline, not a model.
"""

from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from theauditflow.analysis.quotes import normalise, verify_quote
from theauditflow.llm.port import LlmError, LlmFailure, LlmRequest, LlmResponse, Role
from theauditflow.llm.schema import schema_errors


def _n(text: str) -> str:
    return normalise(text).text


def _free(meta: dict[str, Any], text: str) -> str:
    """Free text as a model that saw masked passages would write it: the worker passes the masker's
    deterministic layers in `meta` when the workspace masks (a fake has no other way to know)."""
    fn = meta.get("mask_text")
    return str(fn(text)) if fn is not None else text


def _as_sent(meta: dict[str, Any], pid: str, passage: str, quote: str) -> str:
    """The gold quote as the model would write it: from the masked passage when the workspace masks."""
    mask = (meta.get("masks") or {}).get(pid)
    v = verify_quote(passage, quote)
    if mask is None or v is None:
        return quote
    return str(mask.masked_slice(v.start, v.end))


class GoldProvider:
    name = "fake"

    def __init__(self, sample_dir: Path) -> None:
        self.gold = yaml.safe_load((sample_dir / "sample.yaml").read_text(encoding="utf-8"))
        expected = yaml.safe_load((sample_dir / "expected.yaml").read_text(encoding="utf-8"))
        # File name to gold id; a name used twice (an exact copy) maps to the first source's file.
        self.gold_id: dict[str, str] = {}
        for gid, rel in expected["files"].items():
            self.gold_id.setdefault(PurePosixPath(rel).name, gid)
        # Google Docs and Sheets keep their name without an extension in the gold set.
        for d in self.gold["documents"]:
            self.gold_id.setdefault(d["name"], d["id"])
        self.answers: dict[str, dict[str, Any]] = {
            f"{std['pack']}:{clause}": a for std in self.gold["standards"] for clause, a in std["requirements"].items()
        }

    def _doc(self, name: str) -> str | None:
        return self.gold_id.get(name) or self.gold_id.get(PurePosixPath(name).stem)

    def complete(self, req: LlmRequest) -> LlmResponse:
        handler = {
            Role.CLAIMS: self._claims,
            Role.SUMMARIZE: self._summarize,
            Role.COMPARE: self._compare,
            Role.TRIAGE: self._triage,
            Role.PREPARE: self._prepare,
            Role.SELECT: self._select,
        }[req.role]
        parsed = handler(req.meta)
        errs = schema_errors(parsed, req.json_schema)
        if errs:
            raise LlmError(LlmFailure.SCHEMA, "; ".join(errs[:3]))
        return LlmResponse(parsed, len(req.user_content) // 4, 60, "end_turn", "fake")

    # claims: every gold quote of this document, labelled with the topic it is listed under
    def _claims(self, meta: dict[str, Any]) -> dict[str, Any]:
        gid = self._doc(meta["document"])
        passages: dict[str, str] = meta["passages"]
        found: list[dict[str, str]] = []
        seen: set[str] = set()

        def add(topic: str, statement: str, q: dict[str, str]) -> None:
            if q["doc"] != gid or _n(q["text"]) in seen:
                return
            for pid, text in passages.items():
                if verify_quote(text, q["text"]):
                    seen.add(_n(q["text"]))
                    sent = _as_sent(meta, pid, text, q["text"])
                    found.append(
                        {"topic": topic, "statement": _free(meta, statement), "passage_id": pid, "quote_text": sent}
                    )
                    return

        for t in self.gold["landscape"]:
            for st in t["statements"]:
                for q in st["quotes"]:
                    add(t["topic"], st["text"], q)
        for c in self.gold["contradictions"]:
            for side in ("a", "b"):
                add(c["topic"], c["explanation"], c[side])
        return {"claims": found[:40]}

    def _match(self, claims: dict[str, dict[str, str]], q: dict[str, str]) -> str | None:
        for cid, c in claims.items():
            if self._doc(c["document"]) == q["doc"] and _n(c["quote"]) == _n(q["text"]):
                return cid
        return None

    def _summarize(self, meta: dict[str, Any]) -> dict[str, Any]:
        out = []
        for t in self.gold["landscape"]:
            if t["topic"] != meta["topic"]:
                continue
            for st in t["statements"]:
                ids = [cid for q in st["quotes"] if (cid := self._match(meta["claims"], q))]
                if ids:
                    out.append({"text": _free(meta, st["text"]), "claim_ids": list(dict.fromkeys(ids))})
        if not out:  # a topic the gold set does not summarise: one plain statement per claim
            out = [{"text": "The documents mention this topic.", "claim_ids": list(meta["claims"])[:12]}]
        return {"statements": out[:5]}

    def _compare(self, meta: dict[str, Any]) -> dict[str, Any]:
        pairs = []
        for c in self.gold["contradictions"]:
            if c["topic"] != meta["topic"]:
                continue
            a, b = self._match(meta["claims"], c["a"]), self._match(meta["claims"], c["b"])
            if a and b:
                pairs.append(
                    {
                        "claim_a": a,
                        "claim_b": b,
                        "explanation": _free(meta, c["explanation"]),
                        "requirement_keys": [(meta.get("aliases") or {}).get(k, k) for k in c["requirements"]],
                    }
                )
        return {"pairs": pairs}

    def _triage(self, meta: dict[str, Any]) -> dict[str, Any]:
        a = self.answers.get(meta["requirement"])
        if a is None:
            return {"state": "unclear_interview", "basis": "absence", "rationale": "Not in the gold set.", "quotes": []}
        quotes = []
        for q in a["quotes"]:
            for pid, p in meta["passages"].items():
                if self._doc(p["document"]) == q["doc"] and verify_quote(p["text"], q["text"]):
                    quotes.append({"passage_id": pid, "quote_text": _as_sent(meta, pid, p["text"], q["text"])})
                    break
        return {
            "state": a["state"],
            "basis": a["basis"],
            "rationale": _free(meta, a["rationale"]),
            "quotes": quotes[:3],
        }

    # select: the passages that hold a gold quote for this requirement, then the rest in order
    def _select(self, meta: dict[str, Any]) -> dict[str, Any]:
        a = self.answers.get(meta["requirement"], {})
        hits = [
            pid
            for pid, p in meta["passages"].items()
            for q in a.get("quotes", [])
            if self._doc(p["document"]) == q["doc"] and verify_quote(p["text"], q["text"])
        ]
        rest = [pid for pid in meta["passages"] if pid not in hits]
        return {"passage_ids": list(dict.fromkeys(hits + rest))[:24]}

    def _prepare(self, meta: dict[str, Any]) -> dict[str, Any]:
        a = self.answers.get(meta["requirement"], {})
        text = a.get("action") or "Find the evidence for this requirement, or ask about it in the interview."
        questions = [{**q, "text": _free(meta, q["text"])} for q in a.get("questions", [])[:3]]
        return {"action": _free(meta, text)[:300], "questions": questions}
