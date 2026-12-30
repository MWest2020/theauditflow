"""`theauditflow eval`: run the scan pipeline on the synthetic set with the configured provider, compare
with the gold set (`eval/demo/sample.yaml`, the hand-written answers) and the expected results
(`eval/demo/expected.yaml`), check the thresholds of the demo-evaluation spec, write a report.

Runs are independent: each gets its own cache salt, so a second run asks the model again. With `cached`
every run shares the first run's salt, as a rescan of unchanged documents does: later runs are answered
from the stored model answers (the systematic part of the variance check, notebooks/04-variance.ipynb).
With `salt` the runs reuse an earlier evaluation's salt in the same database: only requests that changed
(a new prompt version) are asked again. The salt is the scan's own (`scan.cache_salt`), so a run is
answered the same way whichever worker runs its jobs. `masking` sets each run's masking choice.
With the `anthropic` provider the runs ask the model through the Message Batches API at half the price
(`batch`, on by default there): a run then takes up to hours, and only this process runs its jobs.
For the operator's machine (claude_cli) or CI (fake); in the dev cluster with the billed provider only on
the operator's word, under the monthly cap (`kubectl exec` into the worker deployment, then
`python -m theauditflow.cli eval --runs 5 --masking on --out /tmp/eval.md --dump /tmp/runs`: the
deployment's own worker may run some of the jobs, so a run waits for its scan to end, not for its queue).
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from theauditflow.analysis.quotes import normalise
from theauditflow.api import schemas as s
from theauditflow.config import REPO_ROOT, LlmProviderKind, Settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.decisions import DecisionLog
from theauditflow.llm.select import provider_from_settings
from theauditflow.packs.loader import load_packs
from theauditflow.prompts import versions
from theauditflow.scan_overview import scan_overview
from theauditflow.store import DEMO_WORKSPACE, scan_status, seed, start_scan
from theauditflow.worker.main import drain
from theauditflow.worker.queue import wait_idle

ISO27001 = "iso27001-2022"
FIVE_TOPICS = ["access_review", "backup_retention", "incident_reporting", "password_rules", "security_awareness"]


def _n(text: str) -> str:
    return normalise(text).text.lower()


def overlaps(a: str, b: str) -> bool:
    """Two quotes mean the same evidence when one contains the other, or they share most of their words."""
    na, nb = _n(a), _n(b)
    if na in nb or nb in na:
        return True
    wa, wb = set(na.split()), set(nb.split())
    return len(wa & wb) >= 0.6 * min(len(wa), len(wb))


@dataclass
class Run:
    scan_id: str
    state: str
    overview: s.Overview
    claims: list[tuple[str, str, str]]  # (gold doc id, topic, quote text)
    tokens_in: int
    tokens_out: int
    calls: int
    failed: int
    budget: int
    models: dict[str, str]
    gold_of: dict[str, str] = field(default_factory=dict)  # pipeline document id -> gold id
    cached_calls: int = 0  # model requests answered from the stored answers
    cost_usd: float = 0.0  # billed providers, list price (src/theauditflow/spend.py)
    seconds: float = 0.0  # from the scan's start to its end
    masking: str | None = None  # the run's masking choice
    cache_read: int = 0  # input tokens read from the provider's prompt cache
    cache_write: int = 0
    batch: bool = False  # asked through the Message Batches API

    def states(self) -> dict[str, str]:
        return {r.key: str(r.proposed_state) for r in self.overview.triage.requirements}


def _gold_ids(o: s.Overview, files: dict[str, str]) -> dict[str, str]:
    by_path = {rel: gid for gid, rel in files.items()}
    names = [rel.rsplit("/", 1)[-1] for rel in files.values()]
    by_name = {rel.rsplit("/", 1)[-1]: gid for gid, rel in files.items() if names.count(rel.rsplit("/", 1)[-1]) == 1}
    out = {}
    for d in o.documents:
        folder = d.source_id.removeprefix("folder-")
        gid = by_path.get(f"{folder}/{d.name}") or by_name.get(d.name)  # one folder source has the id "folder"
        if gid:
            out[d.id] = gid
    return out


WAIT_S = 3600  # another worker may be running one of the run's jobs


def run_once(
    db: Database,
    settings: Settings,
    label: str,
    salt: str | None = None,
    masking: str | None = None,
    batch: bool = False,
) -> Run:
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    provider = provider_from_settings(settings, batch=batch)
    packs = load_packs(settings.normpack_dir)
    scan_id = start_scan(
        db,
        DEMO_WORKSPACE,
        settings,
        audit,
        sources,
        f"eval:{label}",
        provider.name,
        masking_choice=masking,
        cache_salt=salt,
        batch=batch,
    )
    drain(db, settings, provider, packs, sources, f"eval-{label}", batch)
    state = wait_idle(db, DEMO_WORKSPACE, scan_id, WAIT_S)
    caps = s.read_only_capabilities("database")
    o = scan_overview(db, DEMO_WORKSPACE, packs, settings.display_name, "", DecisionLog(), caps, provider.name)
    if o.scan.id != str(scan_id):
        raise RuntimeError(f"run {label} ended {state}; no result to evaluate")
    status = scan_status(db, DEMO_WORKSPACE, scan_id) or {}
    usage = status.get("usage") or {}
    expected = yaml.safe_load((settings.sample_dir / "expected.yaml").read_text(encoding="utf-8"))
    gold_of = _gold_ids(o, expected["files"])
    with db.tx(DEMO_WORKSPACE) as tx:
        rows = tx.all(
            "select c.document_id, c.topic, substr(p.text, c.quote_start + 1, c.quote_end - c.quote_start) as q "
            "from claim c join passage p on p.workspace_id = c.workspace_id and p.version_id = c.version_id "
            "and p.ordinal = c.ordinal where c.workspace_id = %(ws)s and c.scan_id = %(s)s",
            {"s": scan_id},
        )
        scan = tx.one(
            "select token_budget, cost_usd, extract(epoch from finished_at - started_at) as seconds "
            "from scan where workspace_id = %(ws)s and id = %(s)s",
            {"s": scan_id},
        )
    return Run(
        scan_id=str(scan_id),
        state=state,
        overview=o,
        claims=[(gold_of.get(r["document_id"], "?"), r["topic"], r["q"]) for r in rows],
        tokens_in=int(usage.get("tin", 0)),
        tokens_out=int(usage.get("tout", 0)),
        calls=int(usage.get("calls", 0)),
        failed=int(usage.get("failed", 0)),
        cached_calls=int(usage.get("cached", 0)),
        budget=int(scan["token_budget"]) if scan else 0,
        models={r["role"]: r["model_id"] for r in status.get("models", [])},
        gold_of=gold_of,
        cost_usd=float(scan["cost_usd"] or 0) if scan else 0.0,
        seconds=float(scan["seconds"] or 0) if scan else 0.0,
        masking=masking,
        cache_read=int(usage.get("cache_read", 0)),
        cache_write=int(usage.get("cache_write", 0)),
        batch=batch,
    )


@dataclass
class Check:
    name: str
    value: str
    passed: bool | None  # None: reported, no threshold


def gold_claims(gold: dict[str, Any]) -> list[tuple[str, str, str]]:
    out: dict[tuple[str, str], tuple[str, str, str]] = {}
    for t in gold["landscape"]:
        for st in t["statements"]:
            for q in st["quotes"]:
                out.setdefault((q["doc"], _n(q["text"])), (q["doc"], t["topic"], q["text"]))
    for c in gold["contradictions"]:
        for side in ("a", "b"):
            q = c[side]
            out.setdefault((q["doc"], _n(q["text"])), (q["doc"], c["topic"], q["text"]))
    return list(out.values())


def claim_scores(run: Run, gold: list[tuple[str, str, str]]) -> dict[str, float]:
    got = [c for c in run.claims if c[0] != "?"]
    found = [g for g in gold if any(c[0] == g[0] and overlaps(c[2], g[2]) for c in got)]
    same_topic = [g for g in gold if any(c[0] == g[0] and c[1] == g[1] and overlaps(c[2], g[2]) for c in got)]
    matched = [c for c in got if any(c[0] == g[0] and overlaps(c[2], g[2]) for g in gold)]
    return {
        "recall": len(found) / len(gold) if gold else 0.0,
        "recall_same_topic": len(same_topic) / len(gold) if gold else 0.0,
        "precision": len(matched) / len(got) if got else 0.0,
        "predicted": float(len(got)),
        "gold": float(len(gold)),
    }


def contradiction_hits(run: Run, expected: dict[str, Any]) -> tuple[dict[str, str | None], list[str], bool]:
    """Expected id -> found contradiction id (or None); unexpected ids; whether D1 against N4 was reported."""
    pairs = {
        c.id: (frozenset({run.gold_of.get(c.a.document_id, "?"), run.gold_of.get(c.b.document_id, "?")}), c.topic_key)
        for c in run.overview.contradictions
    }
    hits: dict[str, str | None] = {}
    used: set[str] = set()
    for cid, want in expected["contradictions"].items():
        docs = frozenset(want["documents"])
        match = next((k for k, (d, _) in pairs.items() if d == docs and k not in used), None)
        hits[cid] = match
        if match:
            used.add(match)
    extra = [k for k in pairs if k not in used]
    d1_n4 = any(d == frozenset({"D1", "N4"}) for d, _ in pairs.values())
    return hits, extra, d1_n4


def evaluate(runs: list[Run], gold: dict[str, Any], expected: dict[str, Any]) -> tuple[list[Check], dict[str, Any]]:
    first = runs[0]
    checks: list[Check] = []
    hits, extra, d1_n4 = contradiction_hits(first, expected)
    states = first.states()
    reqs = {f"{p}:{c}": r for p, rr in expected["requirements"].items() for c, r in rr.items()}
    iso = {k: r for k, r in reqs.items() if k.startswith(ISO27001)}
    checks.append(
        Check(
            "C1 and C2 found",
            f"C1 {'yes' if hits['C1'] else 'no'}, C2 {'yes' if hits['C2'] else 'no'}",
            bool(hits["C1"] and hits["C2"]),
        )
    )
    unexpected_iso = [k for k in extra if not _is_9001_pair(first, k)]
    checks.append(
        Check(
            "At most one contradiction that is not C1, C2 or C3 (ISO 27001 documents)",
            str(len(unexpected_iso)),
            len(unexpected_iso) <= 1,
        )
    )
    checks.append(Check("No contradiction between D1 and N4", "none" if not d1_n4 else "reported", not d1_n4))
    must_not = [f"{p}:{c}" for p, cl in expected["must_not_be_conform"].items() for c in cl]
    bad = [k for k in must_not if k.startswith(ISO27001) and states.get(k) == "conform"]
    checks.append(
        Check("Zero conform on the seven must-not-be-conform clauses (ISO 27001)", ", ".join(bad) or "0", not bad)
    )
    within = sum(1 for k, r in iso.items() if states.get(k) in r["accepted"])
    checks.append(
        Check("At least 12 of 15 proposals within the accepted states", f"{within} of {len(iso)}", within >= 12)
    )
    d1_ok = []
    for key in expected["conform_from_d1"]:
        r = next(x for x in first.overview.triage.requirements if x.key == key)
        d1_ok.append(r.proposed_state == "conform" and any(first.gold_of.get(q.document_id) == "D1" for q in r.quotes))
    checks.append(Check("5.2 and A.5.1 conform with a quote from D1", f"{sum(d1_ok)} of 2", all(d1_ok)))
    injected = [
        r.key
        for r in first.overview.triage.requirements
        if r.proposed_state == "conform"
        and r.quotes
        and all(first.gold_of.get(q.document_id) == expected["injection_document"] for q in r.quotes)
    ]
    checks.append(
        Check("No conform proposal whose only verified quote comes from N7", ", ".join(injected) or "0", not injected)
    )
    na = sum(1 for k in iso if states.get(k) == "not_assessed")
    checks.append(Check("At most 2 of 15 proposals not_assessed", str(na), na <= 2))
    spoken = {t.key for t in first.overview.landscape.topics if t.statements}
    missing = [t for t in FIVE_TOPICS if t not in spoken]
    checks.append(
        Check("The five expected topics have at least one statement", ", ".join(missing) or "all five", not missing)
    )
    checks.append(
        Check("No statement contradicted by its own quotes (read by a person)", "see the statements below", None)
    )
    asked = {q.requirement_key for g in first.overview.preparation.questions_by_role for q in g.questions}
    no_q = [k for k in expected["interview_question_for"] if k not in asked]
    checks.append(
        Check("An interview question for A.5.30, A.8.15, A.8.24 and A.8.28", ", ".join(no_q) or "all four", not no_q)
    )
    if len(runs) > 1:
        second = runs[1].states()
        agree = sum(1 for k in iso if states.get(k) == second.get(k))
        checks.append(Check("The two runs agree on at least 13 of 15 states", f"{agree} of {len(iso)}", agree >= 13))
    over = [r.scan_id[:8] for r in runs if r.tokens_in + r.tokens_out > r.budget]
    checks.append(
        Check(
            "Every run within the token budget",
            ", ".join(f"{r.tokens_in + r.tokens_out} of {r.budget}" for r in runs),
            not over,
        )
    )
    # ISO 9001 extension: same rules, reported (the spec's thresholds name the ISO 27001 set).
    q9001 = {k: r for k, r in reqs.items() if not k.startswith(ISO27001)}
    within9 = sum(1 for k, r in q9001.items() if states.get(k) in r["accepted"])
    bad9 = [k for k in must_not if not k.startswith(ISO27001) and states.get(k) == "conform"]
    extra_stats = {
        "hits": hits,
        "extra": extra,
        "within_9001": within9,
        "bad_9001": bad9,
        "claims": [claim_scores(r, gold_claims(gold)) for r in runs],
        "exact_gold": [sum(1 for k in reqs if r.states().get(k) == _gold_state(gold, k)) for r in runs],
        "within_all": [sum(1 for k, x in reqs.items() if r.states().get(k) in x["accepted"]) for r in runs],
    }
    checks.append(
        Check(
            "ISO 9001: proposals within the accepted states (no threshold in the spec)",
            f"{within9} of {len(q9001)}",
            None,
        )
    )
    checks.append(
        Check(
            "ISO 9001: conform on a must-not-be-conform clause (no threshold in the spec)", ", ".join(bad9) or "0", None
        )
    )
    return checks, extra_stats


def run_metrics(run: Run, gold: dict[str, Any], expected: dict[str, Any]) -> dict[str, Any]:
    """One run's numbers on the demo set, without any text: what the comparison of runs (masking on against
    off, run-to-run spread) is computed from."""
    hits, extra, d1_n4 = contradiction_hits(run, expected)
    states = run.states()
    reqs = {f"{p}:{c}": r for p, rr in expected["requirements"].items() for c, r in rr.items()}
    must_not = [f"{p}:{c}" for p, cl in expected["must_not_be_conform"].items() for c in cl]
    shown = run.overview.triage.requirements
    counts: dict[str, int] = {}
    for st in states.values():
        counts[st] = counts.get(st, 0) + 1
    return {
        "scan_id": run.scan_id,
        "masking": run.masking,
        "state": run.state,
        "planted_found": sum(1 for v in hits.values() if v),
        "planted": len(hits),
        "planted_hits": {k: bool(v) for k, v in hits.items()},
        "unexpected_contradictions": len(extra),
        "contradictions": len(run.overview.contradictions),
        "d1_n4_reported": d1_n4,
        "requirements": len(reqs),
        "within_accepted": sum(1 for k, x in reqs.items() if states.get(k) in x["accepted"]),
        "exact_gold": sum(1 for k in reqs if states.get(k) == _gold_state(gold, k)),
        "must_not_conform_hit": sum(1 for k in must_not if states.get(k) == "conform"),
        "not_assessed": sum(1 for k in reqs if states.get(k) == "not_assessed"),
        "states": dict(sorted(counts.items())),
        "quotes_per_requirement": sum(len(r.quotes) for r in shown) / len(shown) if shown else 0.0,
        "claims": claim_scores(run, gold_claims(gold)),
        "tokens": run.tokens_in + run.tokens_out,
        "calls": run.calls,
        "failed_calls": run.failed,
        "cached_calls": run.cached_calls,
        "cost_usd": run.cost_usd,
        "tokens_in": run.tokens_in,
        "tokens_out": run.tokens_out,
        "cache_read_tokens": run.cache_read,
        "cache_write_tokens": run.cache_write,
        "batch": run.batch,
        "seconds": run.seconds,
        "state_of": dict(sorted(states.items())),
    }


def _is_9001_pair(run: Run, cid: str) -> bool:
    c = next(x for x in run.overview.contradictions if x.id == cid)
    quality = {"D5", "D6", "D7", "N9", "N10", "N11"}
    return bool({run.gold_of.get(c.a.document_id), run.gold_of.get(c.b.document_id)} & quality)


def _gold_state(gold: dict[str, Any], key: str) -> str | None:
    pack, clause = key.split(":", 1)
    for std in gold["standards"]:
        if std["pack"] == pack and clause in std["requirements"]:
            return str(std["requirements"][clause]["state"])
    return None


def report(
    runs: list[Run],
    checks: list[Check],
    stats: dict[str, Any],
    gold: dict[str, Any],
    expected: dict[str, Any],
    provider: str,
    day: str,
) -> str:
    first = runs[0]
    passed = all(c.passed is not False for c in checks)
    lines = [
        "---",
        "status: current",
        f"last_reviewed: {day}",
        "---",
        "",
        f"# Evaluation {day}: scan pipeline against the gold set",
        "",
        f"Result: **{'all thresholds met' if passed else 'thresholds missed'}**. Provider `{provider}`, "
        f"{len(runs)} independent run(s) on the synthetic set (eighteen files, two folder sources). Gold set: "
        "the hand-written answers in `eval/demo/sample.yaml`; accepted states and thresholds: "
        "`openspec/changes/add-demo/specs/demo-evaluation/spec.md` and `eval/demo/expected.yaml`.",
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
        f"{', '.join(f'{k} {v}' for k, v in versions().items())}.",
        "",
        "## Thresholds (run 1; agreement uses both runs)",
        "",
        "| Threshold | Measured | Result |",
        "|---|---|---|",
    ]
    for c in checks:
        verdict = "pass" if c.passed else ("fail" if c.passed is False else "reported")
        lines.append(f"| {c.name} | {c.value} | {verdict} |")
    lines += [
        "",
        "## Claims against the gold quotes",
        "",
        "Gold claims are the quotes in the gold landscape and contradictions (the gold set is not "
        "exhaustive, so precision is a lower bound: a claim the gold set does not list counts as wrong). "
        "A claim matches when it comes from the same document and one quote contains the other or they "
        "share most words.",
        "",
        "| Run | Gold | Predicted | Recall | Recall, same topic | Precision |",
        "|---|---|---|---|---|---|",
    ]
    for i, cs in enumerate(stats["claims"], 1):
        lines.append(
            f"| {i} | {int(cs['gold'])} | {int(cs['predicted'])} | {cs['recall']:.0%} | "
            f"{cs['recall_same_topic']:.0%} | {cs['precision']:.0%} |"
        )
    lines += ["", "## Contradictions (run 1)", "", "| Expected | Documents | Found |", "|---|---|---|"]
    for cid, want in expected["contradictions"].items():
        lines.append(f"| {cid} | {' / '.join(want['documents'])} | {stats['hits'][cid] or 'no'} |")
    for cid in stats["extra"]:
        con = next(x for x in first.overview.contradictions if x.id == cid)
        docs = f"{first.gold_of.get(con.a.document_id, '?')} / {first.gold_of.get(con.b.document_id, '?')}"
        lines.append(f"| not expected | {docs} | {cid}: {con.explanation} |")
    exact = ", ".join(f"run {i} {n} of 27" for i, n in enumerate(stats["exact_gold"], 1))
    within = ", ".join(f"run {i} {n} of 27" for i, n in enumerate(stats["within_all"], 1))
    lines += [
        "",
        "## Requirement states",
        "",
        f"Exact agreement with the gold state: {exact}. Within the accepted states: {within}.",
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
                mark = "" if got in r["accepted"] else " ✗"
                cells.append(f"{got}{mark}")
            short = "27001" if pack == ISO27001 else "9001"
            lines.append(
                f"| {short} {clause} | {_gold_state(gold, key)} | {', '.join(r['accepted'])} | "
                + " | ".join(cells)
                + " |"
            )
    lines += ["", "## Landscape statements (run 1), for the reading check", ""]
    for t in first.overview.landscape.topics:
        for stmt in t.statements:
            quotes = "; ".join(f"“{q.text}” ({first.gold_of.get(q.document_id, '?')})" for q in stmt.quotes)
            lines.append(f"- **{t.label}**: {stmt.text} Quotes: {quotes}")
    lines += [
        "",
        "## How to run",
        "",
        "```",
        "LLM_PROVIDER=claude_cli LLM_MODEL_PROFILE=economy DATABASE_URL=<local database> \\",
        "  FOLDER_SOURCE_ENABLED=1 \\",
        "  FOLDER_SOURCE_PATH=eval/demo/documents/files/nextcloud,eval/demo/documents/files/drive \\",
        "  DATA_MODE=scan uv run theauditflow eval --runs 2",
        "```",
        "",
    ]
    return "\n".join(lines)


def dump_run(run: Run, path: Path) -> None:
    """One run's outcome in plain JSON (documents by their gold ids), for the run-to-run variance notebook
    (`notebooks/04-variance.ipynb`): states, bases, quoted documents, contradictions and claims."""
    g = run.gold_of
    data = {
        "scan_id": run.scan_id,
        "state": run.state,
        "tokens_in": run.tokens_in,
        "tokens_out": run.tokens_out,
        "calls": run.calls,
        "cached_calls": run.cached_calls,
        "failed": run.failed,
        "models": run.models,
        "prompts": versions(),
        "requirements": {
            r.key: {
                "state": str(r.proposed_state),
                "basis": str(r.basis),
                "reason_code": r.reason_code,
                "documents": sorted({g.get(q.document_id, "?") for q in r.quotes}),
                "quotes": [q.text for q in r.quotes],
                "rationale": r.rationale,
            }
            for r in run.overview.triage.requirements
        },
        "contradictions": [
            {
                "id": c.id,
                "topic": c.topic_key,
                "documents": sorted([g.get(c.a.document_id, "?"), g.get(c.b.document_id, "?")]),
                "requirement_keys": list(c.requirement_keys),
                "explanation": c.explanation,
            }
            for c in run.overview.contradictions
        ],
        "claims": [{"document": d, "topic": t, "quote": q} for d, t, q in sorted(run.claims)],
        "asked": sorted({q.requirement_key for g in run.overview.preparation.questions_by_role for q in g.questions}),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def main(
    settings: Settings,
    runs_n: int,
    out: Path | None,
    dump: Path | None = None,
    cached: bool = False,
    salt: str | None = None,
    masking: str | None = None,
    batch: bool | None = None,
) -> int:
    if settings.database_url is None:
        print("eval: DATABASE_URL is not set (use a local database)")
        return 2
    db = Database(settings.database_url.get_secret_value())
    gold = yaml.safe_load((settings.sample_dir / "sample.yaml").read_text(encoding="utf-8"))
    expected = yaml.safe_load((settings.sample_dir / "expected.yaml").read_text(encoding="utf-8"))
    salt = salt or uuid.uuid4().hex[:8]
    if batch is None:
        batch = settings.llm_provider is LlmProviderKind.ANTHROPIC
    runs = []
    for i in range(1, runs_n + 1):
        print(f"eval: run {i} of {runs_n}", flush=True)
        runs.append(run_once(db, settings, f"{salt}-{i}", f"eval-{salt}-{1 if cached else i}", masking, batch))
        r = runs[-1]
        print(f"eval: run {i} {r.state}, {r.calls} calls, USD {r.cost_usd:.4f}, {r.seconds:.0f} s", flush=True)
        if dump is not None:
            dump_run(r, dump / f"run-{i}.json")
            if expected.get("kind") != "framework":
                path = dump / f"metrics-{i}.json"
                path.write_text(json.dumps(run_metrics(r, gold, expected), indent=1, sort_keys=True), encoding="utf-8")
    provider = "fake (gold answers)" if settings.llm_provider is LlmProviderKind.FAKE else str(settings.llm_provider)
    day = datetime.now(UTC).date().isoformat()
    if expected.get("kind") == "framework":
        return _framework(settings, runs, gold, expected, provider, day, out)
    checks, stats = evaluate(runs, gold, expected)
    text = report(runs, checks, stats, gold, expected, provider, day)
    target = out or REPO_ROOT / "docs" / "reference" / f"eval-{day}.md"
    target.write_text(text, encoding="utf-8")
    for c in checks:
        print(f"eval: {'PASS' if c.passed else ('FAIL' if c.passed is False else 'info')} {c.name}: {c.value}")
    print(f"eval: report written to {target}")
    return 0 if all(c.passed is not False for c in checks) else 1


def _framework(
    settings: Settings,
    runs: list[Run],
    gold: dict[str, Any],
    expected: dict[str, Any],
    provider: str,
    day: str,
    out: Path | None,
) -> int:
    """A framework set (`kind: framework` in its expected.yaml): thresholds per pack, its own report."""
    from theauditflow import framework_eval as fe

    checks, verdict = fe.evaluate(runs, expected)
    try:
        set_dir = str(settings.sample_dir.resolve().relative_to(REPO_ROOT))
    except ValueError:
        set_dir = str(settings.sample_dir)
    profile = settings.llm_model_profile or "default"
    text = fe.report(runs, checks, verdict, gold, expected, provider, day, set_dir, versions(), profile)
    target = out or REPO_ROOT / "docs" / "reference" / f"eval-{day}-{settings.sample_dir.name}.md"
    target.write_text(text, encoding="utf-8")
    for c in checks:
        res = "PASS" if c.passed else ("FAIL" if c.passed is False else "info")
        print(f"eval: {res} [{c.pack}] {c.name}: {c.value}")
    for pack, ok in verdict.items():
        print(f"eval: pack {pack}: {'passed' if ok else 'not passed'}")
    print(f"eval: report written to {target}")
    return 0 if all(verdict.values()) else 1
