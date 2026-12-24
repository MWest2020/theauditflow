"""Mock companies, written by one role and scanned by another, through the product's own API.

The notebooks in this directory call these functions; `tests/test_lab.py` runs the same path with a
fake writer and the fake model provider, so the code here is checked on every change.

- **Writer** (`write_company`): one model call per document with the versioned prompt in
  `prompts/writer.md`. It gets the company profile, the document's brief and the facts that document
  must state, and the subjects no document may mention. It never sees the norm text or the scanner's
  prompts. The facts and the gold answers come from the company's plan in `companies/<id>.yaml`,
  written by hand; the writer only turns them into realistic documents and returns where it wrote
  each fact. Every quote is checked to occur literally in the document; a document whose quotes do not
  check out is written again (twice at most).
- **Scanner** (`scan_run`): talks to a running instance over HTTP only, as a customer's script would:
  create a workspace, upload the norm document, activate it, set the scope, start a scan, wait, read
  the overview. Each run uses a fresh workspace, so no cached model answer is shared between runs.
- **Compare** (`compare`): the overview against the gold answers, with the thresholds of the framework
  evaluations (`src/theauditflow/framework_eval.py`), plus accuracy and run-to-run agreement.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PROMPT = HERE / "prompts" / "writer.md"
COMPANIES = HERE / "companies"
GENERATED = HERE / "generated"
RUNS = HERE / "runs"
NORM = REPO / "eval" / "own-standard" / "nordkade-baseline-2.1.md"
WRITER_MODEL = "claude-sonnet-5-6"
STATES = ("conform", "minor", "major", "unclear_interview")

WRITER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["text", "quotes"],
    "properties": {
        "text": {"type": "string", "minLength": 200, "maxLength": 20000},
        "quotes": {
            "type": "array",
            "maxItems": 20,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["fact", "quote"],
                "properties": {
                    "fact": {"type": "string", "maxLength": 12},
                    "quote": {"type": "string", "maxLength": 400},
                },
            },
        },
    },
}

Writer = Callable[[str, str, dict[str, Any]], dict[str, Any]]


# --- the writer ------------------------------------------------------------------------------------


def prompt_version() -> tuple[str, str]:
    """The writer prompt's version line and the hash of its text (recorded with every generated set)."""
    text = PROMPT.read_text(encoding="utf-8")
    m = re.match(r"^<!-- version: (writer-\d+) -->\n", text)
    if not m:
        raise ValueError("prompts/writer.md has no version line")
    return m[1], hashlib.sha256(text.encode()).hexdigest()[:16]


def system_prompt() -> str:
    return PROMPT.read_text(encoding="utf-8").split("\n", 1)[1].strip()


def load_spec(company: str) -> dict[str, Any]:
    spec: dict[str, Any] = yaml.safe_load((COMPANIES / f"{company}.yaml").read_text(encoding="utf-8"))
    return spec


def subjects() -> dict[str, str]:
    raw = yaml.safe_load((COMPANIES / "_subjects.yaml").read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in raw["subjects"].items()}


def facts_for(spec: dict[str, Any], doc: str) -> list[tuple[str, str]]:
    """(fact id, text) for one document: plan facts as `<clause>#<n>`, contradiction sides as `X1a`/`X1b`."""
    out: list[tuple[str, str]] = []
    for clause, p in spec["plan"].items():
        for i, f in enumerate(p.get("facts") or []):
            if f["doc"] == doc:
                out.append((f"{clause}#{i}", f["text"]))
    for cid, c in (spec.get("contradictions") or {}).items():
        for side in ("a", "b"):
            if c[side]["doc"] == doc:
                out.append((f"{cid}{side}", c[side]["text"]))
    return out


def silent_subjects(spec: dict[str, Any]) -> list[str]:
    """Subjects no document of this company may mention: the requirements its plan leaves open."""
    subj = subjects()
    return [subj[c] for c, p in spec["plan"].items() if p["state"] == "unclear_interview"]


def brief(spec: dict[str, Any], doc: str) -> str:
    d = spec["documents"][doc]
    facts = facts_for(spec, doc)
    lines = [
        f"Organisation: {spec['name']}",
        f"Profile: {spec['profile']}",
        f"Language: {spec['language']}",
        "",
        f"Document to write: {Path(d['file']).stem}",
        f"Kind: {d['kind']}; purpose: {d['purpose']}; length: about {d['words']} words.",
        "",
        "Facts this document must state (id: fact):",
        *[f"- {fid}: {text}" for fid, text in facts],
        "",
        "Do not mention these subjects at all:",
        *[f"- {s}" for s in silent_subjects(spec)],
    ]
    return "\n".join(lines)


def claude_writer(system: str, user: str, schema: dict[str, Any], model: str = WRITER_MODEL) -> dict[str, Any]:
    """One `claude -p` call on the operator's own login (synthetic data only), no tools, JSON out."""
    cmd = [
        shutil.which("claude") or "claude",
        "-p", "--model", model, "--tools", "", "--setting-sources", "", "--strict-mcp-config",
        "--no-session-persistence", "--system-prompt", system, "--output-format", "json",
        "--json-schema", json.dumps(schema),
    ]  # fmt: skip
    keep = ("HOME", "PATH", "USER", "LANG", "TERM", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME")
    env = {k: v for k, v in os.environ.items() if k in keep}
    proc = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=600, check=False, env=env)
    out = json.loads(proc.stdout) if proc.stdout.strip() else {}
    if proc.returncode != 0 or out.get("is_error") or not isinstance(out.get("structured_output"), dict):
        raise RuntimeError(f"writer call failed: exit {proc.returncode} {proc.stderr.strip()[:200]}")
    parsed: dict[str, Any] = out["structured_output"]
    usage = out.get("usage") or {}
    parsed["_usage"] = {
        "input": int(usage.get("input_tokens", 0))
        + int(usage.get("cache_read_input_tokens", 0))
        + int(usage.get("cache_creation_input_tokens", 0)),
        "output": int(usage.get("output_tokens", 0)),
    }
    return parsed


def _norm(text: str) -> str:
    text = re.sub(r"[*_`#>|]", "", text)
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", text).strip().lower()


def check_quotes(text: str, quotes: list[dict[str, str]], wanted: list[str]) -> tuple[dict[str, str], list[str]]:
    """The quotes that occur in the text (whitespace and Markdown markers aside), and what is wrong."""
    body = _norm(text)
    good: dict[str, str] = {}
    problems: list[str] = []
    for q in quotes:
        if q["fact"] not in wanted:
            continue
        if len(q["quote"]) < 20:
            problems.append(f"{q['fact']}: quote too short")
        elif _norm(q["quote"]) not in body:
            problems.append(f"{q['fact']}: quote not found literally in the text")
        else:
            good.setdefault(q["fact"], q["quote"])
    problems += [f"{f}: no quote" for f in wanted if f not in good and not any(p.startswith(f + ":") for p in problems)]
    return good, problems


def write_company(company: str, writer: Writer | None = None, out: Path | None = None, tries: int = 3) -> Path:
    """Write every document of one company and its gold answers. Returns the company's directory."""
    spec = load_spec(company)
    call = writer or claude_writer
    target = (out or GENERATED) / company
    if target.exists():
        shutil.rmtree(target)
    files = target / "documents" / spec["folder"]
    files.mkdir(parents=True)
    version, digest = prompt_version()
    log: dict[str, Any] = {"prompt": version, "prompt_sha256": digest, "model": WRITER_MODEL, "documents": {}}
    quotes: dict[str, tuple[str, str]] = {}  # fact id -> (doc, quote)
    for doc, d in spec["documents"].items():
        wanted = [fid for fid, _ in facts_for(spec, doc)]
        problems: list[str] = []
        for attempt in range(1, tries + 1):
            user = brief(spec, doc)
            if problems:
                user += "\n\nYour previous answer had these problems; fix them:\n" + "\n".join(
                    f"- {p}" for p in problems
                )
            got = call(system_prompt(), user, WRITER_SCHEMA)
            good, problems = check_quotes(got["text"], got["quotes"], wanted)
            if not problems:
                break
        if problems:
            raise RuntimeError(f"{company} {doc}: quotes still wrong after {tries} tries: {problems}")
        (files / d["file"]).write_text(got["text"].rstrip() + "\n", encoding="utf-8")
        quotes.update({f: (doc, q) for f, q in good.items()})
        log["documents"][doc] = {"file": d["file"], "attempts": attempt, "usage": got.get("_usage", {})}
    gold = gold_from(spec, quotes)
    (target / "gold.yaml").write_text(yaml.safe_dump(gold, allow_unicode=True, sort_keys=False, width=110), "utf-8")
    log["generated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    (target / "writer-log.json").write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")
    return target


def gold_from(spec: dict[str, Any], quotes: dict[str, tuple[str, str]]) -> dict[str, Any]:
    """The gold answers in the framework-evaluation format, with the pack id left as `own`."""
    requirements: dict[str, Any] = {}
    states: dict[str, Any] = {}
    for clause, p in spec["plan"].items():
        evidence = [quotes[f"{clause}#{i}"][0] for i in range(len(p.get("facts") or []))]
        for c in (spec.get("contradictions") or {}).values():
            if clause in c["requirements"]:
                evidence += [c["a"]["doc"], c["b"]["doc"]]
        requirements[clause] = {"accepted": list(p["accepted"]), "evidence": sorted(set(evidence))}
        states[clause] = {
            "state": p["state"],
            "quotes": [
                {"doc": quotes[f"{clause}#{i}"][0], "text": quotes[f"{clause}#{i}"][1]}
                for i in range(len(p.get("facts") or []))
            ],
        }
    return {
        "kind": "framework",
        "name": f"Own standard (Nordkade 2.1, fictional) on {spec['name']} (fictional)",
        "company": spec["id"],
        "files": {doc: f"{spec['folder']}/{d['file']}" for doc, d in spec["documents"].items()},
        "contradictions": {
            cid: {
                "topic": c["topic"],
                "documents": [c["a"]["doc"], c["b"]["doc"]],
                "requirements": [f"own:{r}" for r in c["requirements"]],
                "quotes": {"a": quotes[f"{cid}a"][1], "b": quotes[f"{cid}b"][1]},
            }
            for cid, c in (spec.get("contradictions") or {}).items()
        },
        "requirements": {"own": requirements},
        "must_not_be_conform": {"own": [c for c, p in spec["plan"].items() if p["state"] in ("minor", "major")]},
        "gold": states,
        "thresholds": {},
    }


# --- the scanner: the product's own API, nothing else ---------------------------------------------


class Http(Protocol):
    def get(self, url: str, **kw: Any) -> Any: ...
    def post(self, url: str, **kw: Any) -> Any: ...
    def put(self, url: str, **kw: Any) -> Any: ...


def _ok(r: Any, what: str) -> Any:
    if r.status_code >= 300:
        raise RuntimeError(f"{what}: HTTP {r.status_code} {r.text[:300]}")
    return r.json() if r.status_code != 204 else None


def scan_run(
    http: Http,
    label: str,
    norm: Path = NORM,
    wait: Callable[[], None] | None = None,
    timeout_s: int = 3600,
) -> dict[str, Any]:
    """One independent run: a new workspace, the norm uploaded and activated, scope, scan, overview."""
    ws = _ok(http.post("/v1/workspaces", json={"name": label}), "create workspace")["id"]
    base = f"/v1/workspaces/{ws}"
    body = {
        "file_name": norm.name,
        "content_type": "text/markdown",
        "data_base64": base64.b64encode(norm.read_bytes()).decode(),
    }
    std = _ok(http.post(f"{base}/standards", json=body), "upload the standard")
    std = _ok(
        http.post(
            f"{base}/standards/{std['id']}/activation", json={"licence_confirmed": True, "revision": std["revision"]}
        ),
        "activate",
    )
    _ok(http.put(f"{base}/scope", json={"items": [{"pack": std["id"]}]}), "scope")
    scan = _ok(http.post(f"{base}/scans"), "start the scan")
    if wait is not None:
        wait()
    started = time.monotonic()
    while True:
        status = _ok(http.get(f"{base}/scans/{scan['id']}"), "scan status")
        if status["state"] not in ("queued", "running"):
            break
        if time.monotonic() - started > timeout_s:
            raise TimeoutError(f"scan {scan['id']} still {status['state']} after {timeout_s}s")
        time.sleep(5)
    overview = _ok(http.get(f"{base}/overview"), "overview")
    return {"label": label, "workspace": ws, "standard": std["id"], "status": status, "overview": overview}


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = int(s.getsockname()[1])
    s.close()
    return port


@dataclass
class Stack:
    base_url: str
    password: str
    procs: list[subprocess.Popen[bytes]]


@contextmanager
def local_stack(
    documents: Path,
    database_url: str,
    provider: str = "claude_cli",
    profile: str = "economy",
    log_dir: Path | None = None,
) -> Iterator[Stack]:
    """The API and one worker of this repository on this machine, reading `documents` as a folder source.
    Synthetic data only; `claude_cli` uses the operator's own login."""
    port = free_port()
    password = "lab-" + hashlib.sha256(os.urandom(16)).hexdigest()[:16]
    env = {
        **os.environ,
        "DATABASE_URL": database_url,
        "DATA_MODE": "scan",
        "DATA_CLASS": "synthetic",
        "AUTH_MODE": "password",
        "COOKIE_SECURE": "false",
        "DEMO_PASSWORD": password,
        "SESSION_SECRET": hashlib.sha256(os.urandom(16)).hexdigest(),
        "BASE_URL": f"http://127.0.0.1:{port}",
        "FOLDER_SOURCE_ENABLED": "1",
        "FOLDER_SOURCE_PATH": str(documents),
        "LLM_PROVIDER": provider,
        "LLM_MODEL_PROFILE": profile,
    }
    logs = log_dir or (RUNS / "logs")
    logs.mkdir(parents=True, exist_ok=True)
    uv = shutil.which("uv") or "uv"
    subprocess.run([uv, "run", "theauditflow", "migrate"], cwd=REPO, env=env, check=True, capture_output=True)
    procs = []
    for name, args in (("api", ["api", "--host", "127.0.0.1", "--port", str(port)]), ("worker", ["worker"])):
        out = (logs / f"{name}.log").open("ab")
        procs.append(
            subprocess.Popen(
                [uv, "run", "theauditflow", *args], cwd=REPO, env=env, stdout=out, stderr=out, start_new_session=True
            )
        )
    try:
        for _ in range(120):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=1):
                    break
            except OSError:
                time.sleep(0.5)
        yield Stack(f"http://127.0.0.1:{port}", password, procs)
    finally:
        for p in procs:
            with suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGTERM)
        for p in procs:
            try:
                p.wait(20)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)


def fresh_database(server_url: str, name: str) -> str:
    """An empty database `name` on a PostgreSQL server the caller may create databases on (dropped first
    when it exists). Returns its URL. One per company keeps runs apart from the operator's data."""
    from urllib.parse import urlsplit, urlunsplit

    import psycopg

    if not re.fullmatch(r"lab_[a-z0-9_]{1,40}", name):
        raise ValueError("database names here start with lab_ and use a-z, 0-9 and _")
    with psycopg.connect(server_url, autocommit=True) as conn:
        conn.execute(f"drop database if exists {name} with (force)")  # type: ignore[arg-type]
        conn.execute(f"create database {name}")  # type: ignore[arg-type]
    p = urlsplit(server_url)
    return urlunsplit((p.scheme, p.netloc, f"/{name}", p.query, ""))


def signed_in(stack: Stack) -> Any:
    import httpx

    c = httpx.Client(base_url=stack.base_url, timeout=60, headers={"Origin": stack.base_url})
    _ok(c.post("/v1/session", json={"password": stack.password}), "sign in")
    return c


def save_run(company: str, n: int, run: dict[str, Any], runs_dir: Path | None = None) -> Path:
    d = (runs_dir or RUNS) / company
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"run-{n}.json"
    path.write_text(json.dumps(run, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


# --- compare -------------------------------------------------------------------------------------


def _as_run(run: dict[str, Any], files: dict[str, str]) -> Any:
    if str(REPO / "src") not in sys.path:
        sys.path.insert(0, str(REPO / "src"))
    from theauditflow.api import schemas as s
    from theauditflow.evaluation import Run, _gold_ids

    o = s.Overview.model_validate(run["overview"])
    st = run["status"]
    return Run(
        scan_id=st["id"],
        state=st["state"],
        overview=o,
        claims=[],
        tokens_in=st["input_tokens"],
        tokens_out=st["output_tokens"],
        calls=st["llm_calls"],
        failed=st["failed_calls"],
        budget=st["token_budget"],
        models=st["model_ids"],
        gold_of=_gold_ids(o, files),
    )


def compare(
    company_dir: Path, runs: list[dict[str, Any]], provider: str = "claude_cli", profile: str = "economy"
) -> dict[str, Any]:
    """Accuracy and run-to-run agreement of the runs of one company, the framework-evaluation checks,
    and a Markdown report."""
    from theauditflow import framework_eval as fe

    gold = yaml.safe_load((company_dir / "gold.yaml").read_text(encoding="utf-8"))
    pack = runs[0]["standard"]
    expected = json.loads(json.dumps(gold).replace('"own:', f'"{pack}:'))
    expected["requirements"] = {pack: expected["requirements"]["own"]}
    expected["must_not_be_conform"] = {pack: expected["must_not_be_conform"]["own"]}
    rs = [_as_run(r, gold["files"]) for r in runs]
    checks, verdict = fe.evaluate(rs, expected)
    sample = {
        "standards": [{"pack": pack, "requirements": {c: {"state": g["state"]} for c, g in gold["gold"].items()}}]
    }
    day = datetime.now(UTC).date().isoformat()
    from theauditflow.prompts import versions as prompt_versions

    versions = prompt_versions()
    report = fe.report(
        rs,
        checks,
        verdict,
        sample,
        expected,
        provider,
        day,
        (str(company_dir.relative_to(REPO)) if company_dir.is_relative_to(REPO) else str(company_dir)),
        versions,
        profile,
    )
    rel = str(company_dir.relative_to(REPO)) if company_dir.is_relative_to(REPO) else str(company_dir)
    report = report.replace(f"`{rel}/sample.yaml`", f"`{rel}/gold.yaml` (key `gold`)")
    report = report.replace(f"`{rel}/expected.yaml`", f"`{rel}/gold.yaml`")
    report = report.split("\n## How to run\n")[0] + (
        "\n## How to run\n\nNotebooks 1 to 3 in `notebooks/` ([the lab](../how-to/own-standards-lab.md)); the writer "
        f"prompt and its hash are in `{rel}/writer-log.json`. The runs are fresh workspaces on one local instance, "
        "each importing `eval/own-standard/nordkade-baseline-2.1.md` through the API.\n"
    )
    keys = [f"{pack}:{c}" for c in gold["gold"]]
    per_run = []
    for r in rs:
        st = r.states()
        per_run.append(
            {
                "scan": r.scan_id[:8],
                "exact": sum(1 for k in keys if st.get(k) == gold["gold"][k.split(":", 1)[1]]["state"]),
                "within_accepted": sum(
                    1 for k in keys if st.get(k) in expected["requirements"][pack][k.split(":", 1)[1]]["accepted"]
                ),
                "tokens": r.tokens_in + r.tokens_out,
            }
        )
    agree = None
    if len(rs) > 1:
        a, b = rs[0].states(), rs[1].states()
        agree = sum(1 for k in keys if a.get(k) == b.get(k))
    hits, extra = fe.contradiction_hits(rs[0], expected)
    return {
        "company": gold["company"],
        "requirements": len(keys),
        "runs": per_run,
        "runs_agree": agree,
        "contradictions_found": sum(1 for v in hits.values() if v),
        "contradictions_planted": len(hits),
        "unexpected_contradictions": len(extra),
        "passed": verdict.get(pack, False),
        "report": report,
    }


def summary(results: list[dict[str, Any]]) -> str:
    """One Markdown table over the companies: accuracy per run and run-to-run agreement."""
    lines = [
        "| Company | Requirements | Exact gold state (run 1 / run 2) | Within accepted (run 1 / run 2) | Runs agree "
        "| Contradictions found | Not expected | Tokens per run | Passed |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        n = r["requirements"]
        exact = " / ".join(f"{x['exact']}" for x in r["runs"])
        within = " / ".join(f"{x['within_accepted']}" for x in r["runs"])
        tokens = " / ".join(f"{x['tokens']:,}" for x in r["runs"])
        lines.append(
            f"| {r['company']} | {n} | {exact} of {n} | {within} of {n} | {r['runs_agree']} of {n} | "
            f"{r['contradictions_found']} of {r['contradictions_planted']} | {r['unexpected_contradictions']} | "
            f"{tokens} | {'yes' if r['passed'] else 'no'} |"
        )
    return "\n".join(lines)
