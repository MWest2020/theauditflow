"""Model cost and duration per scan, from a measured scan of the real-size synthetic set (2026-12-24).

    uv run python scripts/cost_model.py            # the tables in docs/reference/pricing-cost-model.md

Measured: one scan with the development route (`claude -p`, alias `sonnet` = claude-sonnet-5-6) of
60 documents of the real-size synthetic set (`scripts/build_realsize_set.py --docs 60`) against the
demo scope (27 requirements) at 40 triage passages. Computed exactly, without a model: which passages
triage would send at 250 and 1,000 documents (the same set builder), for the demo scope and both full
packs, at 40, 80 and 200 passages, with the pipeline's own candidate selection. Extrapolated (marked
below): roles that read the claims (summarize, compare) grow with the number of documents; the share
of requirements that needs preparation; how long a call takes. Every number is a named constant, so
the tables can be recomputed when one changes. Nothing here calls a model or reads a database.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- Prices (USD per million tokens), Claude API price list, read 2026-12-24 ------------------------
# https://platform.claude.com/docs/en/about-claude/pricing: Claude Sonnet 5.5 and 5.6 both $2 input,
# $10 output; no long-context premium up to 1M tokens; Batch API 50 % off; regional (EU) endpoints on
# Bedrock carry a 10 % premium over global endpoints.
PRICE_IN = 2.00
PRICE_OUT = 10.00
REGIONAL_PREMIUM = 1.10
BATCH_DISCOUNT = 0.50
USD_TO_EUR = 0.90  # assumption, not a quoted rate

# --- Measured: scan 9db13d85, 2026-12-24, 60 documents, 27 requirements, 40 passages, concurrency 3 --
MEASURED_DOCS = 60
MEASURED_REQS = 27
MEASURED = {  # role: (calls, input tokens, output tokens); claims without the answer cache
    "claims": (60, 60 * 7_128, 60 * 3_555),
    "summarize": (20, 198_236, 20_584),
    "compare": (20, 223_116, 19_164),
    "triage": (27, 930_242, 22_034),
    "prepare": (21, 39_856, 6_446),
}
MEASURED_SECONDS = 564 + 23 * 6.6  # wall time, plus the 23 claims answered from the cache at 6.6 s each

# Fitted on the 27 triage calls (input tokens against the characters of the passages sent, r = 0.997):
CHARS_PER_TOKEN = 2.184  # Dutch document text with its passage markup, current tokenizer
TRIAGE_FIXED = 1_952  # tokens per triage call besides the passages: prompt, schema, wrapper
DOC_CHARS = {60: 10_693, 250: 10_927, 1_000: 10_829}  # average characters of a document in the set
CLAIMS_FIXED = 7_128 - DOC_CHARS[60] / CHARS_PER_TOKEN  # 2,232 per document
CLAIMS_OUT_SHARE = 3_555 / (DOC_CHARS[60] / CHARS_PER_TOKEN)  # 0.73 of the document read
CLAIMS_OUT_MAX = 40 * 111  # at most 40 claims per document, about 111 tokens each
TRIAGE_OUT = 816
PREPARE_IN, PREPARE_OUT = 1_898, 307
# The development route wraps every call in about 1,050 tokens (measured with a minimal call); on the
# API the structured-output tool prompt is 286 tokens instead.
CLI_WRAPPER, API_TOOL_PROMPT = 1_053, 286

# Exact, from the pipeline's candidate selection on the set builder's output: average characters sent
# per triage call, by documents, scope and passage cap.
SENT_CHARS = {
    (60, "demo"): {40: 70_978, 80: 117_108, 200: 250_189},
    (60, "full"): {40: 58_951, 80: 102_238, 200: 246_912},
    (250, "demo"): {40: 101_494, 80: 167_879, 200: 326_630},
    (250, "full"): {40: 76_129, 80: 126_362, 200: 287_646},
    (1_000, "demo"): {40: 151_723, 80: 244_864, 200: 480_305},
    (1_000, "full"): {40: 103_997, 80: 173_347, 200: 366_597},
}

# --- Extrapolated ------------------------------------------------------------------------------------
TOPICS = 20  # summarize and compare: one call per topic with statements (20 of 28 on this set)
LANDSCAPE_IN_PER_DOC = (198_236 + 223_116) / MEASURED_DOCS  # grows with the claims they read
LANDSCAPE_OUT_PER_DOC = (20_584 + 19_164) / MEASURED_DOCS
PREPARE_SHARE = 21 / 27  # requirements not conform, measured on the demo scope
# Seconds per call at concurrency 3 on the development route (phase duration / calls); triage scales
# with its input, the landscape with the documents.
SECONDS = {"claims": 6.6, "landscape_per_doc": (52 + 168) / MEASURED_DOCS, "triage": 2.3, "prepare": 1.3}
TRIAGE_MAX_PASSAGES = 200  # src/theauditflow/config.py

STANDARDS = {"ISO/IEC 27001 (full pack)": 120, "ISO 9001 (full pack)": 53}
DEMO_SCOPE = 27  # 15 + 12 requirements


@dataclass
class Tokens:
    tin: float = 0.0
    tout: float = 0.0
    calls: float = 0.0

    def add(self, tin: float, tout: float, calls: float) -> None:
        self.tin += tin
        self.tout += tout
        self.calls += calls

    def usd(self, regional: bool = True, batch: bool = False, api: bool = True) -> float:
        """List price; `api` replaces the development route's wrapper by the API's tool prompt."""
        tin = self.tin + (self.calls * (API_TOOL_PROMPT - CLI_WRAPPER) if api else 0)
        f = (REGIONAL_PREMIUM if regional else 1.0) * (BATCH_DISCOUNT if batch else 1.0)
        return f * (tin * PRICE_IN + self.tout * PRICE_OUT) / 1e6


def scan(docs: int, requirements: int, max_passages: int = TRIAGE_MAX_PASSAGES) -> dict[str, Tokens]:
    """Tokens per role for one full scan (no cached answers), as the development route counts them."""
    scope = "demo" if requirements == DEMO_SCOPE else "full"
    t = {r: Tokens() for r in ("claims", "landscape", "triage", "prepare")}
    doc_tokens = DOC_CHARS[docs] / CHARS_PER_TOKEN
    t["claims"].add(docs * (doc_tokens + CLAIMS_FIXED), docs * min(doc_tokens * CLAIMS_OUT_SHARE, CLAIMS_OUT_MAX), docs)
    t["landscape"].add(docs * LANDSCAPE_IN_PER_DOC, docs * LANDSCAPE_OUT_PER_DOC, 2 * TOPICS)
    per_call = SENT_CHARS[(docs, scope)][max_passages] / CHARS_PER_TOKEN + TRIAGE_FIXED
    t["triage"].add(requirements * per_call, requirements * TRIAGE_OUT, requirements)
    prepared = requirements * PREPARE_SHARE
    t["prepare"].add(prepared * PREPARE_IN, prepared * PREPARE_OUT, prepared)
    return t


def seconds(docs: int, requirements: int, max_passages: int = TRIAGE_MAX_PASSAGES, concurrency: int = 3) -> float:
    t = scan(docs, requirements, max_passages)
    measured_triage_call = MEASURED["triage"][1] / MEASURED["triage"][0]
    s = (
        docs * SECONDS["claims"]
        + docs * SECONDS["landscape_per_doc"]
        + requirements * SECONDS["triage"] * (t["triage"].tin / requirements) / measured_triage_call
        + requirements * PREPARE_SHARE * SECONDS["prepare"]
    )
    return s * 3 / concurrency


def total(t: dict[str, Tokens]) -> Tokens:
    s = Tokens()
    for v in t.values():
        s.add(v.tin, v.tout, v.calls)
    return s


def eur(usd: float) -> str:
    return f"EUR {usd * USD_TO_EUR:,.0f}" if usd >= 10 else f"EUR {usd * USD_TO_EUR:,.2f}"


def minutes(s: float) -> str:
    return f"{s / 60:,.0f} min" if s < 5_400 else f"{s / 3_600:,.1f} h"


def main() -> None:
    full = sum(STANDARDS.values())
    print("## Measured: 60 documents, 27 requirements, 40 passages\n")
    print("| Role | Calls | Input tokens | Output tokens | USD (list, global) |")
    print("|---|---|---|---|---|")
    tin = tout = calls = 0
    for role, (c, i, o) in MEASURED.items():
        tin, tout, calls = tin + i, tout + o, calls + c
        print(f"| {role} | {c} | {i:,} | {o:,} | {(i * PRICE_IN + o * PRICE_OUT) / 1e6:,.2f} |")
    m = Tokens(tin, tout, calls)
    print(
        f"| **total** | {calls} | {tin:,} | {tout:,} | {m.usd(regional=False, api=False):,.2f} |\n\n"
        f"Duration {minutes(MEASURED_SECONDS)} at concurrency 3. API, EU endpoint: {eur(m.usd())} per scan, "
        f"{eur(m.usd() / MEASURED_DOCS)} per document.\n"
    )

    print("## Per role, 250 documents, both full packs (173 requirements), 200 passages\n")
    print("| Role | Calls | Input tokens | Output tokens | USD (API, EU, standard) |")
    print("|---|---|---|---|---|")
    t = scan(250, full)
    for role, v in t.items():
        print(f"| {role} | {v.calls:,.0f} | {v.tin:,.0f} | {v.tout:,.0f} | {v.usd():,.2f} |")
    s = total(t)
    print(f"| **total** | {s.calls:,.0f} | {s.tin:,.0f} | {s.tout:,.0f} | {s.usd():,.2f} |\n")

    print("## Cost and duration per scan (API, EU endpoint, no cached answers)\n")
    print("| Documents | Scope | Passages | Tokens | Standard | Batch API | Per document | Duration (3 / 8 at once) |")
    print("|---|---|---|---|---|---|---|---|")
    for docs in (250, 1_000):
        for scope_name, reqs in (("both full packs (173)", full), ("demo scope (27)", DEMO_SCOPE)):
            for cap in (TRIAGE_MAX_PASSAGES, 80, 40):
                s = total(scan(docs, reqs, cap))
                std, bat = s.usd(), s.usd(batch=True)
                dur = f"{minutes(seconds(docs, reqs, cap))} / {minutes(seconds(docs, reqs, cap, 8))}"
                print(
                    f"| {docs:,} | {scope_name} | {cap} | {(s.tin + s.tout) / 1e6:,.1f} M | {eur(std)} | "
                    f"{eur(bat)} | {eur(std / docs)} | {dur} |"
                )

    print("\n## Token budget per plan (tokens as the provider counts them, development route)\n")
    for docs in (250, 1_000):
        s = total(scan(docs, full))
        print(f"- {docs:,} documents, both full packs, 200 passages: {(s.tin + s.tout) / 1e6:,.1f} M tokens")


if __name__ == "__main__":
    main()
