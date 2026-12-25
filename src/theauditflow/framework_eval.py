"""The evaluation of a framework set: one or more norm packs tested on a small synthetic document set.

A set lives in `eval/frameworks/<set>/` (see docs/reference/framework-evals.md): its documents, the
hand-written gold answers (`sample.yaml`) and the accepted states and thresholds (`expected.yaml`,
`kind: framework`). `theauditflow eval` takes this path when the set's `expected.yaml` says so; the demo
set keeps its own thresholds from the demo-evaluation spec.

Every threshold is checked per pack, so a pack is reported as passed or not on its own. The report
names the set, the provider and the model per role; the site may name a pack as tested only when its
row in the report says passed (docs/reference/site-claims.md).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # evaluation imports this module; the import is for types only
    from theauditflow.evaluation import Run

DEFAULT_THRESHOLDS: dict[str, float] = {
    "within_accepted": 0.8,  # share of in-scope proposals within the accepted states (demo spec: 12 of 15)
    "runs_agree": 0.8,  # share of states two runs agree on (demo spec: 13 of 15)
    "max_not_assessed": 0.1,  # share of proposals left not_assessed (demo spec: 2 of 15)
    "max_unexpected_contradictions": 2,  # contradictions the gold set does not list, per set
}


@dataclass
class PackCheck:
    pack: str
    name: str
    value: str
    passed: bool | None  # None: reported, no threshold


def thresholds(expected: dict[str, Any]) -> dict[str, float]:
    out = dict(DEFAULT_THRESHOLDS)
    out.update({k: float(v) for k, v in (expected.get("thresholds") or {}).items()})
    return out


def _docs_of(run: Run, quotes: Sequence[Any]) -> set[str]:
    return {run.gold_of.get(q.document_id, "?") for q in quotes}


LAPSE = "lapse"  # a planted rule plus a record that it is not followed (ADR 0013)


def lapse_hit(want: dict[str, Any], requirements: dict[str, tuple[str, set[str]]]) -> str | None:
    """For a planted lapse (`kind: lapse`): the first of its requirements proposed `minor` with quotes
    from both of its documents, as `minor <key>`; otherwise None. `requirements` maps a requirement key
    to its proposed state and the gold ids of the documents it quotes."""
    if want.get("kind") != LAPSE:
        return None
    docs = set(want["documents"])
    for key in want.get("requirements", []):
        state, quoted = requirements.get(key, ("", set()))
        if state == "minor" and docs <= quoted:
            return f"minor {key}"
    return None


def contradiction_hits(run: Run, expected: dict[str, Any]) -> tuple[dict[str, str | None], list[str]]:
    """Expected contradiction id -> found id (same pair of documents), and the ids nobody expected.

    A planted lapse (`kind: lapse`: a rule in one document, a record in another that it is not
    followed) is also found when triage proposes `minor` for one of its requirements, quoting both
    documents (ADR 0013); a listing with its pair of documents still counts first."""
    pairs = {
        c.id: frozenset({run.gold_of.get(c.a.document_id, "?"), run.gold_of.get(c.b.document_id, "?")})
        for c in run.overview.contradictions
    }
    reqs = {r.key: (str(r.proposed_state), _docs_of(run, r.quotes)) for r in run.overview.triage.requirements}
    hits: dict[str, str | None] = {}
    used: set[str] = set()
    for cid, want in (expected.get("contradictions") or {}).items():
        docs = frozenset(want["documents"])
        match = next((k for k, d in pairs.items() if d == docs and k not in used), None)
        hits[cid] = match or lapse_hit(want, reqs)
        if match:
            used.add(match)
    return hits, [k for k in pairs if k not in used]


def evaluate(runs: list[Run], expected: dict[str, Any]) -> tuple[list[PackCheck], dict[str, bool]]:
    """Checks per pack, and per pack whether every threshold was met."""
    th = thresholds(expected)
    first = runs[0]
    states = first.states()
    by_key = {r.key: r for r in first.overview.triage.requirements}
    asked = {q.requirement_key for g in first.overview.preparation.questions_by_role for q in g.questions}
    hits, extra = contradiction_hits(first, expected)
    checks: list[PackCheck] = []
    for pack, rr in expected["requirements"].items():
        keys = {f"{pack}:{c}": r for c, r in rr.items()}
        n = len(keys)
        within = sum(1 for k, r in keys.items() if states.get(k) in r["accepted"])
        need = math.ceil(th["within_accepted"] * n)
        checks.append(
            PackCheck(pack, "Proposals within the accepted states", f"{within} of {n} (need {need})", within >= need)
        )
        must_not = [f"{pack}:{c}" for c in (expected.get("must_not_be_conform") or {}).get(pack, [])]
        bad = [k.split(":", 1)[1] for k in must_not if states.get(k) == "conform"]
        checks.append(
            PackCheck(
                pack,
                f"Zero conform on the {len(must_not)} must-not-be-conform requirements",
                ", ".join(bad) or "0",
                not bad,
            )
        )
        wrong_source = []
        for k, r in keys.items():
            req = by_key.get(k)
            if req is None or req.proposed_state != "conform" or not r.get("evidence"):
                continue
            if not _docs_of(first, req.quotes) & set(r["evidence"]):
                wrong_source.append(k.split(":", 1)[1])
        checks.append(
            PackCheck(
                pack,
                "Every conform proposal quotes one of its gold evidence documents",
                ", ".join(wrong_source) or "all",
                not wrong_source,
            )
        )
        na = sum(1 for k in keys if states.get(k) == "not_assessed")
        max_na = math.floor(th["max_not_assessed"] * n)
        checks.append(PackCheck(pack, "Proposals not_assessed", f"{na} (at most {max_na})", na <= max_na))
        interview = [k for k, r in keys.items() if r["accepted"] == ["unclear_interview"]]
        no_q = [k.split(":", 1)[1] for k in interview if k not in asked]
        checks.append(
            PackCheck(
                pack,
                f"An interview question for the {len(interview)} requirements only an interview can settle",
                ", ".join(no_q) or "all",
                not no_q,
            )
        )
        mine = [
            cid
            for cid, want in (expected.get("contradictions") or {}).items()
            if any(x.startswith(pack + ":") for x in want.get("requirements", []))
        ]
        missed = [cid for cid in mine if not hits.get(cid)]
        if mine:
            checks.append(
                PackCheck(
                    pack, f"The {len(mine)} planted contradiction(s) found", ", ".join(missed) or "all", not missed
                )
            )
        if len(runs) > 1:
            second = runs[1].states()
            agree = sum(1 for k in keys if states.get(k) == second.get(k))
            need_a = math.ceil(th["runs_agree"] * n)
            checks.append(
                PackCheck(pack, "The two runs agree on the state", f"{agree} of {n} (need {need_a})", agree >= need_a)
            )
    max_extra = int(th["max_unexpected_contradictions"])
    checks.append(
        PackCheck(
            "(set)",
            "Contradictions the gold set does not list",
            f"{len(extra)} (at most {max_extra})",
            len(extra) <= max_extra,
        )
    )
    over = [r.scan_id[:8] for r in runs if r.tokens_in + r.tokens_out > r.budget]
    checks.append(
        PackCheck(
            "(set)",
            "Every run within the token budget",
            ", ".join(f"{r.tokens_in + r.tokens_out} of {r.budget}" for r in runs),
            not over,
        )
    )
    set_ok = all(c.passed is not False for c in checks if c.pack == "(set)")
    verdict = {
        pack: set_ok and all(c.passed is not False for c in checks if c.pack == pack)
        for pack in expected["requirements"]
    }
    return checks, verdict


def _gold_state(gold: dict[str, Any], key: str) -> str:
    pack, clause = key.split(":", 1)
    for std in gold["standards"]:
        if std["pack"] == pack and clause in std["requirements"]:
            return str(std["requirements"][clause]["state"])
    return "?"


def report(
    runs: list[Run],
    checks: list[PackCheck],
    verdict: dict[str, bool],
    gold: dict[str, Any],
    expected: dict[str, Any],
    provider: str,
    day: str,
    set_dir: str,
    prompt_versions: dict[str, str],
    profile: str,
) -> str:
    first = runs[0]
    hits, extra = contradiction_hits(first, expected)
    title = expected.get("name", set_dir)
    lines = [
        "---",
        "status: current",
        f"last_reviewed: {day}",
        "---",
        "",
        f"# Framework evaluation {day}: {title}",
        "",
        f"Provider `{provider}`, model profile `{profile}`, {len(runs)} independent run(s) on the synthetic "
        f"set `{set_dir}` ({len(expected['files'])} files). Gold answers: `{set_dir}/sample.yaml`; accepted "
        f"states and thresholds: `{set_dir}/expected.yaml`; rules: [framework evaluations](framework-evals.md).",
        "",
        "| Pack | Result |",
        "|---|---|",
    ]
    for pack, ok in verdict.items():
        lines.append(f"| `{pack}` | {'**passed**: every threshold met' if ok else '**not passed**'} |")
    lines += [
        "",
        "| Run | Scan | State | Calls | Failed | Input tokens | Output tokens | Budget |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(runs, 1):
        lines.append(
            f"| {i} | `{r.scan_id[:8]}` | {r.state} | {r.calls} | {r.failed} | {r.tokens_in} | "
            f"{r.tokens_out} | {r.budget} |"
        )
    models = sorted({f"{k}: {v}" for r in runs for k, v in r.models.items()})
    lines += [
        "",
        f"Model ids: {', '.join(models) or 'none'}. Prompt versions: "
        f"{', '.join(f'{k} {v}' for k, v in prompt_versions.items())}.",
        "",
        "## Thresholds (run 1; agreement uses both runs)",
        "",
        "| Pack | Threshold | Measured | Result |",
        "|---|---|---|---|",
    ]
    for c in checks:
        res = "pass" if c.passed else ("fail" if c.passed is False else "reported")
        lines.append(f"| `{c.pack}` | {c.name} | {c.value} | {res} |")
    lines += ["", "## Contradictions (run 1)", "", "| Expected | Documents | Found |", "|---|---|---|"]
    for cid, want in (expected.get("contradictions") or {}).items():
        lines.append(f"| {cid} | {' / '.join(want['documents'])} | {hits.get(cid) or 'no'} |")
    for cid in extra:
        con = next(x for x in first.overview.contradictions if x.id == cid)
        docs = f"{first.gold_of.get(con.a.document_id, '?')} / {first.gold_of.get(con.b.document_id, '?')}"
        lines.append(f"| not expected | {docs} | {cid}: {con.explanation} |")
    lines += [
        "",
        "## Requirement states",
        "",
        "| Requirement | Gold | Accepted | " + " | ".join(f"Run {i}" for i in range(1, len(runs) + 1)) + " |",
        "|---|---|---|" + "---|" * len(runs),
    ]
    for pack, rr in expected["requirements"].items():
        for clause, r in rr.items():
            key = f"{pack}:{clause}"
            cells = []
            for run in runs:
                got = run.states().get(key, "?")
                cells.append(got + ("" if got in r["accepted"] else " ✗"))
            lines.append(
                f"| {pack} {clause} | {_gold_state(gold, key)} | {', '.join(r['accepted'])} | "
                + " | ".join(cells)
                + " |"
            )
    lines += ["", "## Rationale per requirement (run 1), for the reading check", ""]
    for req in first.overview.triage.requirements:
        docs = ", ".join(sorted(_docs_of(first, req.quotes))) or "no quote"
        lines.append(f"- **{req.key}** {req.proposed_state} ({docs}): {req.rationale}")
    folders = sorted({rel.split("/", 1)[0] for rel in expected["files"].values()})
    paths = ",".join(f"{set_dir}/documents/files/{f}" for f in folders)
    lines += [
        "",
        "## How to run",
        "",
        "```",
        f"LLM_PROVIDER=claude_cli LLM_MODEL_PROFILE={profile} DATABASE_URL=<a fresh local database> \\",
        f"  SAMPLE_DIR={set_dir} FOLDER_SOURCE_ENABLED=1 FOLDER_SOURCE_PATH={paths} \\",
        "  DATA_MODE=scan uv run theauditflow eval --runs 2 --out <report>",
        "```",
        "",
    ]
    return "\n".join(lines)
