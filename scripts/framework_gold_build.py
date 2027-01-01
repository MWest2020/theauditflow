"""Build a framework set's `sample.yaml` and `expected.yaml` from its authoring file `gold.yaml`.

Used for the full ISO/IEC 27001 sets (`eval/frameworks/iso27001-*`), where every one of 123 requirements
has a hand-written gold answer. The authoring file is shorter to write and to review; this conversion is
mechanical: it copies states, quotes, rationales, actions and questions, adds each quote's anchor (the
heading above it), lists as must-not-be-conform every requirement whose accepted states exclude conform,
and stops when a quote is not literally in its document. The gold itself is written by hand, before any
model run, and frozen with the hashes that `--hashes` prints (docs/reference/framework-evals.md).

    uv run python scripts/framework_gold_build.py eval/frameworks/iso27001-saas [--hashes]
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from theauditflow.analysis.quotes import verify_quote

PACK = "iso27001-2022"
STATES = ("conform", "minor", "major", "unclear_interview")


def _anchor(text: str, quote: str) -> str:
    at = text.find(quote)
    heading = ""
    for line in text[: max(at, 0)].splitlines():
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
    return f"Heading: {heading}" if heading else "Page 1"


def build(set_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    src = yaml.safe_load((set_dir / "gold.yaml").read_text(encoding="utf-8"))
    folder = src["folder"]
    files = {gid: f"{folder}/{d[0]}" for gid, d in src["documents"].items()}
    texts = {gid: (set_dir / "documents" / "files" / rel).read_text(encoding="utf-8") for gid, rel in files.items()}

    def quote(doc: str, text: str) -> dict[str, str]:
        if doc not in texts or not verify_quote(texts[doc], text):
            raise SystemExit(f"{set_dir.name}: quote not in {doc}: {text!r}")
        return {"doc": doc, "anchor": _anchor(texts[doc], text), "text": text}

    contradictions = []
    for cid, c in (src.get("contradictions") or {}).items():
        contradictions.append(
            {
                "id": cid,
                "topic": c["topic"],
                "explanation": c["explanation"],
                "requirements": [f"{PACK}:{r}" for r in c["requirements"]],
                "a": quote(*c["a"]),
                "b": quote(*c["b"]),
            }
        )
    reqs: dict[str, Any] = {}
    accepted: dict[str, Any] = {}
    for clause, r in src["requirements"].items():
        state = r["s"]
        if state not in STATES or r["acc"][0] != state or not set(r["acc"]) <= set(STATES):
            raise SystemExit(f"{set_dir.name} {clause}: bad state or accepted list")
        a: dict[str, Any] = {
            "state": state,
            "basis": "quote" if r["q"] else "absence",
            "rationale": r["r"],
            "quotes": [quote(d, t) for d, t in r["q"]],
        }
        if state != "conform":
            a["action"] = r["a"]
            a["questions"] = [{"role": role, "text": t} for role, t in r.get("qs", [])]
        reqs[clause] = a
        acc: dict[str, Any] = {"accepted": list(r["acc"]), "evidence": list(r["ev"])}
        hit = [cid for cid, c in (src.get("contradictions") or {}).items() if clause in c["requirements"]]
        if hit:
            acc["contradiction"] = hit[0]
        accepted[clause] = acc
    sample = {
        "workspace": src["workspace"],
        "audit_id": src["audit_id"],
        "documents": [
            {"id": gid, "source": folder, "name": d[0], "media_type": "markdown", "modified": d[1], "author": d[2]}
            for gid, d in src["documents"].items()
        ],
        "landscape": [],
        "contradictions": contradictions,
        "standards": [{"pack": PACK, "requirements": reqs}],
    }
    expected = {
        "kind": "framework",
        "name": src["name"],
        "files": files,
        "contradictions": {
            c["id"]: {
                "topic": c["topic"],
                "documents": [c["a"]["doc"], c["b"]["doc"]],
                "requirements": c["requirements"],
            }
            for c in contradictions
        },
        "requirements": {PACK: accepted},
        "must_not_be_conform": {PACK: [c for c, r in accepted.items() if "conform" not in r["accepted"]]},
        "thresholds": {},
    }
    if src.get("token_budget"):
        expected["token_budget"] = int(src["token_budget"])
    return sample, expected


def _dump(data: dict[str, Any], header: str) -> str:
    return header + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=1000)


def hashes(set_dir: Path) -> list[tuple[str, str]]:
    """SHA-256 of every file that fixes the gold: documents, authoring file, sample and expected."""
    paths = sorted(p for p in set_dir.rglob("*") if p.is_file())
    return [(str(p.relative_to(set_dir)), hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths]


def main(argv: list[str]) -> int:
    set_dir = Path(argv[0])
    src = yaml.safe_load((set_dir / "gold.yaml").read_text(encoding="utf-8"))
    sample, expected = build(set_dir)
    head = src.get("header", "")
    (set_dir / "sample.yaml").write_text(_dump(sample, head), encoding="utf-8")
    (set_dir / "expected.yaml").write_text(
        _dump(expected, "# Accepted states, generated from gold.yaml by scripts/framework_gold_build.py.\n"),
        encoding="utf-8",
    )
    counts = {s: sum(1 for r in src["requirements"].values() if r["s"] == s) for s in STATES}
    print(f"{set_dir.name}: {len(src['requirements'])} requirements, {counts}")
    if "--hashes" in argv:
        for rel, h in hashes(set_dir):
            print(f"{h}  {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
