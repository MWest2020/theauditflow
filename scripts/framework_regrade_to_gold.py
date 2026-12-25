# ruff: noqa: E501
"""Turn the blind re-grade of 25 December 2026 into sample.yaml and expected.yaml of the iso-cloud-privacy set.

Mechanical: states, quotes, rationale, actions and questions are the blind grader's answer
(eval/frameworks/iso-cloud-privacy/regrade/blind-grade-2026-12-25.yaml); the documents, landscape and
contradiction ids come from the previous gold at commit 54e048e. Run once from the repository root:

    uv run python scripts/framework_regrade_to_gold.py . eval/frameworks/iso-cloud-privacy/regrade/blind-grade-2026-12-25.yaml
"""

import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(sys.argv[1])
AGY = Path(sys.argv[2])
SET = ROOT / "eval/frameworks/iso-cloud-privacy"


def _old(name: str) -> dict:
    out = subprocess.run(
        ["git", "show", f"54e048e:eval/frameworks/iso-cloud-privacy/{name}"], cwd=ROOT, check=True, capture_output=True
    )
    return yaml.safe_load(out.stdout.decode("utf-8"))


old_s = _old("sample.yaml")
old_e = _old("expected.yaml")
files = old_e["files"]
by_name = {v.split("/", 1)[1]: k for k, v in files.items()}
texts = {k: (SET / "documents/files" / v).read_text() for k, v in files.items()}
agy = yaml.safe_load(AGY.read_text())
MAP = {  # previous edition -> new edition, same subject (pack notes)
    "iso27017-2015": (
        "iso27017-2026",
        {
            "CLD.6.3.1": "CLD.5.38",
            "CLD.8.1.5": "5.11",
            "CLD.9.5.1": "CLD.8.35",
            "CLD.9.5.2": "8.9",
            "CLD.12.4.5": "8.16",
            "CLD.13.1.4": "8.20",
            "10.1.1": "8.24",
            "12.1.3": "8.6",
            "12.3.1": "8.13",
            "12.4.1": "8.15",
            "16.1.2": "6.8",
            "16.1.7": "5.28",
        },
    ),
    "iso27018-2019": ("iso27018-2025", None),
    "iso27701-2019": (
        "iso27701-2025",
        {
            "A.7.2.1": "A.1.2.2",
            "A.7.2.2": "A.1.2.3",
            "A.7.2.5": "A.1.2.6",
            "A.7.3.3": "A.1.3.4",
            "A.7.3.10": "A.1.3.11",
            "A.7.4.7": "A.1.4.8",
            "A.7.5.1": "A.1.5.2",
            "B.8.2.1": "A.2.2.2",
            "B.8.2.4": "A.2.2.5",
            "B.8.2.6": "A.2.2.7",
            "B.8.4.2": "A.2.4.3",
            "B.8.5.8": "A.2.5.9",
        },
    ),
}


def newkey(pack, clause):
    np, m = MAP[pack]
    return np, (m[clause] if m else clause)


def anchor(doc, text):
    t = texts[doc]
    i = t.find(text.strip().split("\n")[0][:40])
    head = None
    for line in t[: max(i, 0)].splitlines():
        if line.startswith("#"):
            head = line.lstrip("#").strip()
    if head:
        return f"Heading: {head}"
    ln = t[: max(i, 0)].count("\n") + 1
    return f"Line {ln}"


def q(s):
    return json.dumps(s, ensure_ascii=False)


def quote(qq):
    doc = by_name[qq["doc"]]
    return f"{{doc: {doc}, anchor: {q(anchor(doc, qq['text']))}, text: {q(qq['text'].strip())}}}"


# contradictions: keep the old ids where agy found the same pair of documents
contr = []
for c in agy.get("contradictions") or []:
    docs = {by_name[c["a"]["doc"]], by_name[c["b"]["doc"]]}
    cid = (
        next((x for x, v in old_e["contradictions"].items() if set(v["documents"]) == docs), None)
        or f"X{len(contr) + 1}"
    )
    contr.append((cid, c, sorted(docs)))
req_contr = {r: cid for cid, c, _ in contr for r in c["requirements"]}
old_state = {}
for std in old_s["standards"]:
    for cl, a in std["requirements"].items():
        old_state[newkey(std["pack"], cl)] = (a["state"], old_e["requirements"][std["pack"]][cl]["accepted"], cl)
S = [
    "# Gold answers for the framework set iso-cloud-privacy (docs/reference/framework-evals.md).",
    "# Re-graded blind on 25 December 2026, on the owner's decision, by an independent model (Gemini through agy)",
    "# that saw only the nine synthetic documents, the in-scope requirements of the new-edition packs (clause,",
    "# label, question, documented-information flag) and the state definitions; it saw no model output, no",
    "# evaluation report and not the previous gold. States, quotes, rationale, actions and questions are its",
    "# answer, kept in regrade/ and converted mechanically by scripts/framework_regrade_to_gold.py. The previous gold (24 December, by hand, on",
    "# the 2015/2019 packs) is in git history. The organisation and every document are synthetic: our own",
    "# sentences about a fictional Dutch SaaS provider. No text of any standard is included. Every quote must",
    "# occur literally in its document (tests/test_framework_sets.py checks it).",
    f"workspace: {q(old_s['workspace'])}",
    f"audit_id: {q(old_s['audit_id'])}",
    "documents:",
]
S += [f"  - {{id: {d['id']}, source: {d['source']}, name: {q(d['name'])}}}" for d in old_s["documents"]]
S.append("landscape:")
for t in old_s["landscape"]:
    S.append(f"  - topic: {t['topic']}")
    S.append("    statements:")
    for st in t["statements"]:
        S.append(f"      - text: {q(st['text'])}")
        S.append("        quotes:")
        S += [f"          - {{doc: {x['doc']}, anchor: {q(x['anchor'])}, text: {q(x['text'])}}}" for x in st["quotes"]]
S.append("contradictions:")
for cid, c, _ in contr:
    S += [
        f"  - id: {cid}",
        f"    topic: {next(v['topic'] for x, v in old_e['contradictions'].items() if x == cid)}",
        f"    explanation: {q(c['explanation'])}",
        f"    requirements: {json.dumps(c['requirements'])}",
        f"    a: {quote(c['a'])}",
        f"    b: {quote(c['b'])}",
    ]
S.append("standards:")
E = [
    "# Expected results for the framework set iso-cloud-privacy (docs/reference/framework-evals.md).",
    "# Accepted states per requirement; the first is the gold state in sample.yaml (blind re-grade of 25 December",
    "# 2026). Accepted = the gold state, the neighbour state the blind grader named as defensible, and, for a",
    "# minor or major gold state, the other of the two (ADR 0006: documents alone cannot split minor from major).",
    "# must_not_be_conform = every requirement whose accepted states do not include conform.",
    "kind: framework",
    'name: "ISO/IEC 27017:2026, 27018:2025 and 27701:2025 on a fictional Dutch SaaS provider"',
    "files:",
]
E += [f"  {k}: {v}" for k, v in files.items()]
E.append("contradictions:")
for cid, c, docs in contr:
    E.append(
        f"  {cid}: {{topic: {next(v['topic'] for x, v in old_e['contradictions'].items() if x == cid)}, documents: [{', '.join(docs)}], requirements: {json.dumps(c['requirements'])}}}"
    )
E.append("requirements:")
mnc = {}
diffs = []
cur = None
for r in agy["requirements"]:
    pack, cl = r["pack"], str(r["clause"])
    if pack != cur:
        S += [f"- pack: {pack}", "  requirements:"]
        E.append(f"  {pack}:")
        cur = pack
    st = r["state"]
    acc = [st] + [a for a in (r.get("also_acceptable") or []) if a != st]
    if st in ("minor", "major"):
        other = "major" if st == "minor" else "minor"
        if other not in acc:
            acc.append(other)
    ev = []
    for e in r.get("evidence") or []:
        k = by_name[e]
        if k not in ev:
            ev.append(k)
    quotes = r.get("quotes") or []
    S += [
        f"    {q(cl)}:",
        f"      state: {st}",
        f"      basis: {'quote' if quotes else 'absence'}",
        f"      rationale: {q(r['rationale'].strip())}",
    ]
    S.append("      quotes:" if quotes else "      quotes: []")
    S += [f"        - {quote(x)}" for x in quotes]
    if st != "conform":
        if r.get("action"):
            S.append(f"      action: {q(r['action'].strip())}")
        if r.get("interview_question"):
            S += [
                "      questions:",
                f"        - {{role: security_officer, text: {q(r['interview_question'].strip())}}}",
            ]
    extra = f", contradiction: {req_contr[pack + ':' + cl]}" if pack + ":" + cl in req_contr else ""
    E.append(f"    {q(cl)}: {{accepted: [{', '.join(acc)}], evidence: [{', '.join(ev)}]{extra}}}")
    if "conform" not in acc:
        mnc.setdefault(pack, []).append(cl)
    o = old_state[(pack, cl)]
    if o[0] != st or set(o[1]) != set(acc):
        diffs.append((pack, o[2], cl, o[0], o[1], st, acc))
E.append("must_not_be_conform:")
E += [f"  {p}: {json.dumps(v)}" for p, v in mnc.items()]
E.append("thresholds: {}")
(SET / "sample.yaml").write_text("\n".join(S) + "\n")
(SET / "expected.yaml").write_text("\n".join(E) + "\n")
for d in diffs:
    print("DIFF", *d)
