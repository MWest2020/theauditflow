"""Score the full ISO/IEC 27001 evaluation: every requirement, two synthetic organisations, N runs each.

Reads each set's frozen gold (`expected.yaml`) and the runs' dumps (`theauditflow eval --dump`), and
writes the tables of docs/reference/eval-2027-01-02-iso27001-full.md: per organisation the framework
thresholds per run (notebooks/lab.py, the same checks as src/theauditflow/framework_eval.py), per clause
group and per Annex A theme the agreement with the gold, the share within the accepted states, false
"covered" on gold major gaps and run-to-run stability, with Wilson 95 % intervals, and per requirement the
state of every run. Pass rule, fixed before the first run: a set passes when its run 1 meets every
framework threshold and runs 1 and 2 agree on at least 80 % (framework-evals.md); ISO 27001 passes when
both sets pass and no run proposes conform for a requirement whose gold state is major.

    uv run python scripts/iso27001_full_score.py --out <report tables.md> --json <summary.json> \
        saas=eval/frameworks/iso27001-saas:eval/iso27001-full/2027-01-02/saas \
        logistics=eval/frameworks/iso27001-logistics:eval/iso27001-full/2027-01-02/logistics
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "notebooks"))
sys.path.insert(0, str(ROOT / "src"))
import lab  # noqa: E402

PACK = "iso27001-2022"
SHORT = {"conform": "C", "minor": "m", "major": "M", "unclear_interview": "?", "not_assessed": "na"}
GROUPS = [
    ("Clause 4", "4."),
    ("Clause 5", "5."),
    ("Clause 6", "6."),
    ("Clause 7", "7."),
    ("Clause 8", "8."),
    ("Clause 9", "9."),
    ("Clause 10", "10."),
    ("A.5 Organisational", "A.5."),
    ("A.6 People", "A.6."),
    ("A.7 Physical", "A.7."),
    ("A.8 Technological", "A.8."),
]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def pct(k: int, n: int) -> str:
    if n == 0:
        return "n/a"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f} % [{100 * lo:.0f} to {100 * hi:.0f}]"


def group_of(clause: str) -> str:
    for name, prefix in GROUPS:
        if clause.startswith(prefix):
            return name
    raise ValueError(clause)


def load_set(set_dir: Path, dump_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    expected = yaml.safe_load((set_dir / "expected.yaml").read_text(encoding="utf-8"))
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(dump_dir.glob("run-*.json"), key=_n)]
    return expected, runs


def _n(p: Path) -> int:
    return int(p.stem.split("-")[1])


def per_requirement(expected: dict[str, Any], runs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out = {}
    for clause, r in expected["requirements"][PACK].items():
        key = f"{PACK}:{clause}"
        states = [run["requirements"].get(key, {}).get("state", "missing") for run in runs]
        modal, m = Counter(states).most_common(1)[0]
        out[clause] = {
            "gold": r["accepted"][0],
            "accepted": r["accepted"],
            "states": states,
            "modal": modal,
            "stable": m == len(states),
            "exact": sum(1 for s in states if s == r["accepted"][0]),
            "within": sum(1 for s in states if s in r["accepted"]),
            "false_covered_major": sum(1 for s in states if s == "conform" and r["accepted"][0] == "major"),
            "conform_not_allowed": sum(1 for s in states if s == "conform" and "conform" not in r["accepted"]),
        }
    return out


def group_rows(reqs: dict[str, dict[str, Any]], n_runs: int, only: set[str] | None = None) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for name, _ in [*GROUPS, ("All", "")]:
        sel = {c: r for c, r in reqs.items() if (name == "All" or group_of(c) == name) and (only is None or c in only)}
        if not sel:
            continue
        majors = [r for r in sel.values() if r["gold"] == "major"]
        must_not = [r for r in sel.values() if "conform" not in r["accepted"]]
        rows[name] = {
            "requirements": len(sel),
            "run1_exact": sum(1 for r in sel.values() if r["states"][0] == r["gold"]),
            "run1_within": sum(1 for r in sel.values() if r["states"][0] in r["accepted"]),
            "modal_exact": sum(1 for r in sel.values() if r["modal"] == r["gold"]),
            "modal_within": sum(1 for r in sel.values() if r["modal"] in r["accepted"]),
            "all_exact": sum(r["exact"] for r in sel.values()),
            "all_within": sum(r["within"] for r in sel.values()),
            "proposals": len(sel) * n_runs,
            "majors": len(majors),
            "false_covered_major": sum(r["false_covered_major"] for r in sel.values()),
            "major_proposals": len(majors) * n_runs,
            "must_not": len(must_not),
            "conform_not_allowed": sum(r["conform_not_allowed"] for r in sel.values()),
            "must_not_proposals": len(must_not) * n_runs,
            "stable": sum(1 for r in sel.values() if r["stable"]),
        }
    return rows


def framework_verdict(expected: dict[str, Any], runs: list[dict[str, Any]], v: dict[str, Any]) -> dict[str, Any]:
    """Run 1 against every threshold, runs 1 and 2 agreement, as the framework report decides."""
    rr = expected["requirements"][PACK]
    th = lab._thresholds(expected)
    first = v["packs"][PACK]["per_run"][0]
    n = len(rr)
    agree = sum(
        1
        for c in rr
        if runs[0]["requirements"].get(f"{PACK}:{c}", {}).get("state")
        == runs[1]["requirements"].get(f"{PACK}:{c}", {}).get("state")
    )
    need_agree = math.ceil(th["runs_agree"] * n)
    extra = v["unexpected_per_run"][0]
    tokens_ok = all(r["tokens_in"] + r["tokens_out"] <= int(expected.get("token_budget", 3_000_000)) for r in runs)
    need = math.ceil(th["within_accepted"] * n)
    max_na = math.floor(th["max_not_assessed"] * n)
    max_extra = int(th["max_unexpected_contradictions"])
    checks = {
        "within": (f"{first['within']} of {n} (need {need})", first["within"] >= need),
        "conform_on_must_not": (str(first["bad_conform"]), first["bad_conform"] == 0),
        "conform_quotes_evidence": (f"{first['wrong_source']} without", first["wrong_source"] == 0),
        "not_assessed": (f"{first['not_assessed']} (at most {max_na})", first["not_assessed"] <= max_na),
        "interview_questions": (f"{first['no_question']} missing", first["no_question"] == 0),
        "planted_found": (", ".join(first["missed"]) or "all", not first["missed"]),
        "runs_agree": (f"{agree} of {n} (need {need_agree})", agree >= need_agree),
        "unexpected": (f"{extra} (at most {max_extra})", extra <= max_extra),
        "token_budget": ("all runs within" if tokens_ok else "over", tokens_ok),
    }
    return {"checks": checks, "passed": all(ok for _, ok in checks.values())}


def main(argv: list[str]) -> int:
    out_md = Path(argv[argv.index("--out") + 1])
    out_json = Path(argv[argv.index("--json") + 1])
    specs = [a for a in argv if "=" in a and ":" in a]
    lines: list[str] = []
    summary: dict[str, Any] = {"sets": {}}
    all_reqs: dict[str, dict[str, dict[str, Any]]] = {}
    for spec in specs:
        name, paths = spec.split("=", 1)
        set_dir, dump_dir = (ROOT / p for p in paths.split(":", 1))
        expected, runs = load_set(set_dir, dump_dir)
        v = lab.variance(runs, expected)
        reqs = per_requirement(expected, runs)
        all_reqs[name] = reqs
        verdict = framework_verdict(expected, runs, v)
        p = v["packs"][PACK]
        summary["sets"][name] = {
            "runs": len(runs),
            "framework_passed": verdict["passed"],
            "checks": {k: {"value": val, "passed": ok} for k, (val, ok) in verdict["checks"].items()},
            "runs_passed_on_their_own": p["runs_passed"],
            "per_run": p["per_run"],
            "unexpected_per_run": v["unexpected_per_run"],
            "planted_found": v["contradictions"],
            "pairwise_agreement": p["pairwise_agreement"],
            "unanimous": p["unanimous"],
            "groups": group_rows(reqs, len(runs)),
            "tokens": v["tokens"],
            "steps": v["steps"],
        }
    names = list(all_reqs)
    n_runs = {k: summary["sets"][k]["runs"] for k in names}
    false_major = sum(summary["sets"][k]["groups"]["All"]["false_covered_major"] for k in names)
    summary["false_covered_major"] = false_major
    summary["iso27001_passed"] = all(summary["sets"][k]["framework_passed"] for k in names) and false_major == 0

    lines += ["## Verdict per organisation (framework thresholds: run 1, agreement of runs 1 and 2)", ""]
    lines += ["| Threshold | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    labels = {
        "within": "Proposals within the accepted states",
        "conform_on_must_not": "Conform on a must-not-be-conform requirement",
        "conform_quotes_evidence": "Conform proposals that quote none of their gold evidence documents",
        "not_assessed": "Proposals not_assessed",
        "interview_questions": "Interview-only requirements without an interview question",
        "planted_found": "Planted contradictions found",
        "runs_agree": "Runs 1 and 2 agree on the state",
        "unexpected": "Contradictions the gold does not list (run 1)",
        "token_budget": "Every run within the token budget",
    }
    for k, label in labels.items():
        cells = []
        for s in names:
            val, ok = summary["sets"][s]["checks"][k]["value"], summary["sets"][s]["checks"][k]["passed"]
            cells.append(f"{val}, {'pass' if ok else '**fail**'}")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines.append(
        "| **Set result** | "
        + " | ".join("**passed**" if summary["sets"][s]["framework_passed"] else "**not passed**" for s in names)
        + " |"
    )
    lines.append(
        "| Runs that meet every threshold on their own (agreement aside) | "
        + " | ".join(f"{summary['sets'][s]['runs_passed_on_their_own']} of {n_runs[s]}" for s in names)
        + " |"
    )
    lines.append(
        "| Pairwise state agreement between runs | "
        + " | ".join(f"{100 * summary['sets'][s]['pairwise_agreement']:.1f} %" for s in names)
        + " |"
    )
    lines.append(
        "| Requirements with the same state in every run | "
        + " | ".join(f"{summary['sets'][s]['unanimous']} of 123" for s in names)
        + " |"
    )
    lines += ["", f'False "covered" on gold major gaps, all runs of both organisations: **{false_major}**.', ""]

    lines += ["## Per run", ""]
    for s in names:
        lines += [
            f"### {s}",
            "",
            "| Run | Within accepted | Equal to gold | Conform on must-not | Conform without gold evidence | "
            "Not assessed | Interview-only without question | Planted missed | Unexpected contradictions | Tokens | "
            "Every threshold on its own |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        sr = summary["sets"][s]
        for i, (r, extra, tok) in enumerate(zip(sr["per_run"], sr["unexpected_per_run"], sr["tokens"], strict=True), 1):
            ok = r["passed"] and extra <= 2
            lines.append(
                f"| {i} | {r['within']} | {r['exact']} | {r['bad_conform']} | {r['wrong_source']} | "
                f"{r['not_assessed']} | {r['no_question']} | {', '.join(r['missed']) or '-'} | {extra} | {tok:,} | "
                f"{'yes' if ok else 'no'} |"
            )
        lines.append("")

    lines += [
        "## Per clause group and Annex A theme",
        "",
        "Agreement is the share of requirements whose state equals the gold state (exact) or is one of its",
        "accepted states; the modal state is the most common state over the runs. Brackets: Wilson 95 % interval",
        "over the requirements of the group (the runs of one requirement are not independent, so the interval",
        "is over requirements, not proposals). False covered: conform proposed for a gold major gap, counted",
        "over every run. Stable: the same state in every run.",
        "",
    ]
    for s in [*names, "both"]:
        rows = summary["sets"][s]["groups"] if s != "both" else _combine([summary["sets"][x]["groups"] for x in names])
        summary.setdefault("combined_groups", rows if s == "both" else summary.get("combined_groups"))
        lines += [
            f"### {s}",
            "",
            "| Group | Requirements | Modal state equals gold | Modal state within accepted | Run 1 within accepted | "
            "False covered on gold major (proposals) | Conform where not accepted (proposals) | Stable |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for g, r in rows.items():
            lines.append(
                f"| {g} | {r['requirements']} | {pct(r['modal_exact'], r['requirements'])} | "
                f"{pct(r['modal_within'], r['requirements'])} | {pct(r['run1_within'], r['requirements'])} | "
                f"{r['false_covered_major']} of {r['major_proposals']} | "
                f"{r['conform_not_allowed']} of {r['must_not_proposals']} | {r['stable']} of {r['requirements']} |"
            )
        lines.append("")

    lines += [
        "## Per requirement",
        "",
        "C conform, m minor, M major, ? unclear_interview, na not_assessed. Gold first, then the accepted",
        "states, then the state of each run; ✗ marks a run outside the accepted states.",
        "",
        "| Clause | " + " | ".join(f"{s}: gold | {s}: accepted | {s}: runs" for s in names) + " |",
        "|---|" + "---|---|---|" * len(names),
    ]
    for clause in all_reqs[names[0]]:
        cells = []
        for s in names:
            r = all_reqs[s][clause]
            runs_txt = " ".join(SHORT.get(x, x) + ("" if x in r["accepted"] else "✗") for x in r["states"])
            cells += [SHORT[r["gold"]], "/".join(SHORT[a] for a in r["accepted"]), runs_txt]
        lines.append(f"| {clause} | " + " | ".join(cells) + " |")
    lines.append("")
    summary["requirements"] = all_reqs
    out_md.write_text("\n".join(lines), encoding="utf-8")
    out_json.write_text(json.dumps(summary, indent=1, sort_keys=True, default=str), encoding="utf-8")
    print(f"ISO 27001 passed: {summary['iso27001_passed']}; false covered on gold majors: {false_major}")
    for s in names:
        print(f"{s}: framework {'passed' if summary['sets'][s]['framework_passed'] else 'not passed'}")
    return 0


def _combine(groups: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for g in groups:
        for name, r in g.items():
            acc = out.setdefault(name, dict.fromkeys(r, 0))
            for k, v in r.items():
                acc[k] += v
    return out


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
