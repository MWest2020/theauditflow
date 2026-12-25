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
                **({"kind": c["kind"]} if c.get("kind") else {}),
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
    return _scan_and_read(http, ws, std["id"], label, wait, timeout_s)


def rescan_run(http: Http, workspace: str, standard: str, label: str, timeout_s: int = 3600) -> dict[str, Any]:
    """A new scan in a workspace of an earlier run, as a customer would start one: every model request
    that did not change is answered from that workspace's stored answers, a changed prompt asks again."""
    return _scan_and_read(http, workspace, standard, label, None, timeout_s)


def _scan_and_read(
    http: Http, ws: str, standard: str, label: str, wait: Callable[[], None] | None, timeout_s: int
) -> dict[str, Any]:
    base = f"/v1/workspaces/{ws}"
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
    return {"label": label, "workspace": ws, "standard": standard, "status": status, "overview": overview}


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
        "| Company | Requirements | Exact gold state (per run) | Within accepted (per run) | Runs 1 and 2 agree "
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


# --- run-to-run variance -------------------------------------------------------------------------
#
# Mark, 25 December: "meerdere evals en een check of we systematisch werken vs probabilistisch". The
# same inputs, the same prompts and model settings, five or more runs, each with its own cache salt (a
# fresh workspace) so every model call is made again: how often does each requirement get the same
# state, which planted contradictions are found in every run, and which step varies.


def load_dumps(folder: Path) -> list[dict[str, Any]]:
    """The runs `theauditflow eval --dump <folder>` wrote, in run order."""
    paths = sorted(folder.glob("run-*.json"), key=lambda p: int(p.stem.split("-")[1]))
    return [json.loads(p.read_text(encoding="utf-8")) for p in paths]


FRAMEWORK_SETS = {
    "iso-cloud-privacy": "share",
    "nen7510": "zorg",
    "bio104": "gemeente",
    "ensia": "gemeente",
    "soc2": "drive",
}
VARIANCE = REPO / "eval" / "variance"


def framework_expected(name: str) -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load(
        (REPO / "eval" / "frameworks" / name / "expected.yaml").read_text(encoding="utf-8")
    )
    return data


def eval_runs(name: str, runs: int, server_url: str, out: Path, database: str | None = None) -> Path:
    """`theauditflow eval --runs <runs> --dump` on the framework set `name`, in a new database on the lab
    server (the name must not exist yet: nothing is dropped). Returns the folder with run-<n>.json."""
    from urllib.parse import urlsplit, urlunsplit

    import psycopg

    if name not in FRAMEWORK_SETS:
        raise ValueError(f"unknown framework set {name!r}; known: {', '.join(FRAMEWORK_SETS)}")
    db = database or f"lab_var_{name.replace('-', '_')}_{datetime.now(UTC):%Y%m%d%H%M}"
    if not re.fullmatch(r"lab_[a-z0-9_]{1,50}", db):
        raise ValueError("database names here start with lab_ and use a-z, 0-9 and _")
    with psycopg.connect(server_url, autocommit=True) as conn:
        conn.execute(f"create database {db}")
    p = urlsplit(server_url)
    target = out / name
    env = {
        **os.environ,
        "DATABASE_URL": urlunsplit((p.scheme, p.netloc, f"/{db}", p.query, "")),
        "DATA_MODE": "scan",
        "DATA_CLASS": "synthetic",
        "DEMO_PASSWORD": "lab-" + hashlib.sha256(os.urandom(16)).hexdigest()[:16],
        "SESSION_SECRET": hashlib.sha256(os.urandom(16)).hexdigest(),
        "SAMPLE_DIR": f"eval/frameworks/{name}",
        "FOLDER_SOURCE_ENABLED": "1",
        "FOLDER_SOURCE_PATH": f"eval/frameworks/{name}/documents/files/{FRAMEWORK_SETS[name]}",
        "LLM_PROVIDER": "claude_cli",
        "LLM_MODEL_PROFILE": "economy",
    }
    uv = shutil.which("uv") or "uv"
    subprocess.run([uv, "run", "theauditflow", "migrate"], cwd=REPO, env=env, check=True, capture_output=True)
    cmd = [
        uv,
        "run",
        "theauditflow",
        "eval",
        "--runs",
        str(runs),
        "--dump",
        str(target),
        "--out",
        str(target / "report.md"),
    ]
    subprocess.run(cmd, cwd=REPO, env=env, check=False)
    return target


def lab_run_as_dump(run: dict[str, Any], files: dict[str, str]) -> dict[str, Any]:
    """A run saved by notebook 2 (overview and status) in the shape of an eval dump. Each run imported the
    standard into its own workspace, under its own id; requirement keys get the prefix `own:` instead."""
    r = _as_run(run, files)
    g = r.gold_of
    o = r.overview

    def own(key: str) -> str:
        return "own:" + key.split(":", 1)[1]

    return {
        "scan_id": r.scan_id,
        "tokens_in": r.tokens_in,
        "tokens_out": r.tokens_out,
        "requirements": {
            own(q.key): {
                "state": str(q.proposed_state),
                "basis": str(q.basis),
                "documents": sorted({g.get(x.document_id, "?") for x in q.quotes}),
            }
            for q in o.triage.requirements
        },
        "contradictions": [
            {"documents": sorted([g.get(c.a.document_id, "?"), g.get(c.b.document_id, "?")]), "topic": c.topic_key}
            for c in o.contradictions
        ],
        "claims": [],
        "asked": sorted({own(q.requirement_key) for grp in o.preparation.questions_by_role for q in grp.questions}),
    }


def lab_expected(company: str) -> dict[str, Any]:
    """A company's gold.yaml as a framework expected file, its standard under the pack id `own`."""
    data: dict[str, Any] = yaml.safe_load((GENERATED / company / "gold.yaml").read_text(encoding="utf-8"))
    return data


def lab_dumps(company: str, runs_dir: Path | None = None) -> list[dict[str, Any]]:
    """The runs notebook 2 saved for `company`, as eval dumps."""
    files = lab_expected(company)["files"]
    paths = sorted(((runs_dir or RUNS) / company).glob("run-*.json"), key=lambda p: int(p.stem.split("-")[1]))
    return [lab_run_as_dump(json.loads(p.read_text(encoding="utf-8")), files) for p in paths]


def save_dumps(dumps: list[dict[str, Any]], folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for i, d in enumerate(dumps, 1):
        (folder / f"run-{i}.json").write_text(
            json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8"
        )
    return folder


def _pairs(n: int) -> list[tuple[int, int]]:
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def _jaccard(a: set[Any], b: set[Any]) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def _single_run_checks(run: dict[str, Any], pack: str, rr: dict[str, Any], expected: dict[str, Any]) -> dict[str, Any]:
    """The framework-evaluation thresholds that one run can meet on its own (all but the agreement)."""
    import math

    th = _thresholds(expected)
    reqs = run["requirements"]
    keys = {f"{pack}:{c}": r for c, r in rr.items()}
    n = len(keys)
    state = {k: reqs.get(k, {}).get("state") for k in keys}
    within = sum(1 for k, r in keys.items() if state[k] in r["accepted"])
    must_not = [f"{pack}:{c}" for c in (expected.get("must_not_be_conform") or {}).get(pack, [])]
    bad_conform = [k for k in must_not if state.get(k) == "conform"]
    wrong_source = [
        k
        for k, r in keys.items()
        if state[k] == "conform" and r.get("evidence") and not set(reqs[k]["documents"]) & set(r["evidence"])
    ]
    na = sum(1 for k in keys if state[k] == "not_assessed")
    interview = [k for k, r in keys.items() if r["accepted"] == ["unclear_interview"]]
    no_q = [k for k in interview if k not in set(run.get("asked", []))]
    hits = _planted_hits(run, expected.get("contradictions") or {})
    mine = {
        cid: w
        for cid, w in (expected.get("contradictions") or {}).items()
        if any(x.startswith(pack + ":") for x in w.get("requirements", []))
    }
    missed = [cid for cid in mine if not hits[cid]]
    ok = (
        within >= math.ceil(th["within_accepted"] * n)
        and not bad_conform
        and not wrong_source
        and na <= math.floor(th["max_not_assessed"] * n)
        and not no_q
        and not missed
    )
    return {
        "within": within,
        "exact": sum(1 for k, r in keys.items() if state[k] == r["accepted"][0]),
        "bad_conform": len(bad_conform),
        "wrong_source": len(wrong_source),
        "not_assessed": na,
        "no_question": len(no_q),
        "missed": missed,
        "passed": ok,
    }


def _thresholds(expected: dict[str, Any]) -> dict[str, float]:
    if str(REPO / "src") not in sys.path:
        sys.path.insert(0, str(REPO / "src"))
    from theauditflow import framework_eval as fe

    return fe.thresholds(expected)


def _planted_hits(run: dict[str, Any], planted: dict[str, Any]) -> dict[str, bool]:
    """Per planted contradiction whether a listing with its pair of documents is there; each listing
    counts for one planted contradiction only. A planted lapse (`kind: lapse`) is also found as a
    `minor` on one of its requirements quoting both documents (framework_eval.contradiction_hits)."""
    if str(REPO / "src") not in sys.path:
        sys.path.insert(0, str(REPO / "src"))
    from theauditflow import framework_eval as fe

    left = [frozenset(c["documents"]) for c in run["contradictions"]]
    reqs = {k: (r.get("state", ""), set(r.get("documents", []))) for k, r in run["requirements"].items()}
    hits = {}
    for cid, w in planted.items():
        docs = frozenset(w["documents"])
        listed = docs in left
        if listed:
            left.remove(docs)
        hits[cid] = listed or fe.lapse_hit(w, reqs) is not None
    return hits


def _unexpected(run: dict[str, Any], planted: dict[str, Any]) -> int:
    """Listed contradictions that no planted one accounts for, counted as the evaluation does: each
    planted contradiction takes one listing with its pair of documents (framework_eval.contradiction_hits)."""
    left = [frozenset(c["documents"]) for c in run["contradictions"]]
    for w in planted.values():
        docs = frozenset(w["documents"])
        if docs in left:
            left.remove(docs)
    return len(left)


def variance(runs: list[dict[str, Any]], expected: dict[str, Any]) -> dict[str, Any]:
    """Run-to-run variance of N runs on the same inputs, per pack and per pipeline step."""
    from collections import Counter

    n = len(runs)
    if n < 2:
        raise ValueError("variance needs at least two runs")
    planted = expected.get("contradictions") or {}
    out: dict[str, Any] = {"runs": n, "packs": {}, "requirements": [], "contradictions": {}, "steps": {}}
    all_keys: list[str] = []
    for pack, rr in expected["requirements"].items():
        keys = [f"{pack}:{c}" for c in rr]
        all_keys += keys
        unanimous, modal_hits, pair_agree = 0, 0, []
        for k in keys:
            states = [r["requirements"].get(k, {}).get("state", "missing") for r in runs]
            bases = [r["requirements"].get(k, {}).get("basis", "missing") for r in runs]
            counts = Counter(states)
            modal, m = counts.most_common(1)[0]
            unanimous += m == n
            modal_hits += m
            accepted = rr[k.split(":", 1)[1]]["accepted"]
            out["requirements"].append(
                {
                    "key": k,
                    "gold": accepted[0],
                    "accepted": accepted,
                    "states": states,
                    "modal": modal,
                    "agreement": m / n,
                    "flips": n - m,
                    "within": sum(1 for x in states if x in accepted),
                    "basis_same": len(set(bases)) == 1,
                    "documents_same": len({tuple(r["requirements"].get(k, {}).get("documents", [])) for r in runs})
                    == 1,
                }
            )
        for i, j in _pairs(n):
            a, b = runs[i]["requirements"], runs[j]["requirements"]
            pair_agree.append(
                sum(1 for k in keys if a.get(k, {}).get("state") == b.get(k, {}).get("state")) / len(keys)
            )
        per_run = [_single_run_checks(r, pack, rr, expected) for r in runs]
        out["packs"][pack] = {
            "requirements": len(keys),
            "unanimous": unanimous,
            "modal_agreement": modal_hits / (n * len(keys)),
            "pairwise_agreement": sum(pair_agree) / len(pair_agree),
            "runs_passed": sum(1 for x in per_run if x["passed"]),
            "per_run": per_run,
        }
    run_hits = [_planted_hits(r, planted) for r in runs]
    for cid in planted:
        out["contradictions"][cid] = sum(1 for h in run_hits if h[cid])
    found_sets = [frozenset(frozenset(c["documents"]) for c in r["contradictions"]) for r in runs]
    out["unexpected_per_run"] = [_unexpected(r, planted) for r in runs]
    max_extra = int(_thresholds(expected)["max_unexpected_contradictions"])
    for p in out["packs"].values():  # a run passes only when the set's own threshold holds too
        p["runs_passed"] = sum(
            1
            for x, extra in zip(p["per_run"], out["unexpected_per_run"], strict=True)
            if x["passed"] and extra <= max_extra
        )
    steps: dict[str, Any] = {}
    claims = [r.get("claims") or [] for r in runs]
    if all(claims):
        qsets = [{(c["document"], _norm(c["quote"])) for c in cl} for cl in claims]
        steps["claims: same quotes (mean pairwise Jaccard)"] = sum(
            _jaccard(qsets[i], qsets[j]) for i, j in _pairs(n)
        ) / len(_pairs(n))
        topic_of = [{(c["document"], _norm(c["quote"])): c["topic"] for c in cl} for cl in claims]
        shared = [q for q in set.intersection(*qsets)]
        steps["claims: quotes found in every run"] = len(shared)
        steps["claims: same topic for a quote found in every run"] = (
            sum(1 for q in shared if len({t[q] for t in topic_of}) == 1) / len(shared) if shared else 1.0
        )
        steps["claims: share labelled other (mean)"] = (
            sum(sum(1 for c in cl if c["topic"] == "other") / len(cl) for cl in claims) / n
        )
    steps["compare: identical set of contradictions (pairs of runs)"] = sum(
        1 for i, j in _pairs(n) if found_sets[i] == found_sets[j]
    ) / len(_pairs(n))
    reqs = [x for x in out["requirements"]]
    steps["triage: state identical in every run"] = sum(1 for x in reqs if x["flips"] == 0) / len(reqs)
    steps["triage: basis identical in every run"] = sum(1 for x in reqs if x["basis_same"]) / len(reqs)
    steps["triage and select: same quoted documents in every run"] = sum(1 for x in reqs if x["documents_same"]) / len(
        reqs
    )
    out["steps"] = steps
    out["tokens"] = [r["tokens_in"] + r["tokens_out"] for r in runs]
    return out


def variance_report(name: str, v: dict[str, Any]) -> str:
    """Markdown tables for one set: per pack, the planted contradictions, the steps, the requirements that flip."""
    n = v["runs"]
    lines = [
        f"### {name} ({n} runs)",
        "",
        "| Pack | Requirements | Same state in all runs | Modal agreement | Pairwise agreement "
        "| Runs passing on their own |",
        "|---|---|---|---|---|---|",
    ]
    for pack, p in v["packs"].items():
        lines.append(
            f"| `{pack}` | {p['requirements']} | {p['unanimous']} of {p['requirements']} | "
            f"{p['modal_agreement']:.0%} | {p['pairwise_agreement']:.0%} | {p['runs_passed']} of {n} |"
        )
    if v["contradictions"]:
        lines += ["", "| Planted contradiction | Found in |", "|---|---|"]
        lines += [f"| {cid} | {k} of {n} runs |" for cid, k in v["contradictions"].items()]
    lines += [
        "",
        f"Contradictions the gold set does not list, per run: {', '.join(map(str, v['unexpected_per_run']))}.",
    ]
    lines += ["", "| Step | Measure |", "|---|---|"]
    for k, x in v["steps"].items():
        lines.append(f"| {k} | {x:.0%} |" if isinstance(x, float) else f"| {k} | {x} |")
    flips = [r for r in v["requirements"] if r["flips"]]
    if flips:
        lines += ["", "Requirements whose state differs between runs:", ""]
        lines += ["| Requirement | Gold | Accepted | States per run | Within accepted |", "|---|---|---|---|---|"]
        for r in flips:
            lines.append(
                f"| {r['key']} | {r['gold']} | {', '.join(r['accepted'])} | {', '.join(r['states'])} | "
                f"{r['within']} of {n} |"
            )
    return "\n".join(lines) + "\n"
