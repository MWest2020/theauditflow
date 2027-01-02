"""Model cost and duration per scan, per model profile, from measured scans of the real-size synthetic set.

    uv run python scripts/cost_model.py            # the tables in docs/reference/pricing-cost-model.md

Measured (24 December 2026), all with the development route (`claude -p`) on 60 documents of the
real-size synthetic set (`scripts/build_realsize_set.py --docs 60`) against the demo scope (27
requirements):

- `quality` (Sonnet 5.6 for every role, no selection), 40 triage passages: scan 9db13d85.
- `economy` (models/profiles.yaml: Haiku 5.5 reads, summarises, compares, selects and prepares; Sonnet
  5.6 judges), first at 40 passages without selection (scan cf7658cd), then at 200 passages with
  selection (SELECT_* below), then a rescan with 3 of the 60 documents changed (RESCAN_* below).

Computed exactly, without a model: which passages triage would send at 250 and 1,000 documents (the same
set builder), for the demo scope and both full packs, at 40, 80 and 200 passages, with the pipeline's own
candidate selection. Extrapolated (marked below): roles that read the claims grow with the documents; the
share of requirements that needs preparation; how long a call takes. Every number is a named constant, so
the tables can be recomputed when one changes. Nothing here calls a model or reads a database.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from theauditflow.packs.loader import load_pack

# --- Prices (USD per million tokens), Claude API price list, read 2026-12-24 ------------------------
# https://platform.claude.com/docs/en/about-claude/pricing. Sonnet 5.6: $2 input, $10 output at any
# prompt length. Haiku 5.5: $0.10 / $0.50 for prompts up to 100,000 tokens, $0.50 / $2.50 above.
# Batch API 50 % off; regional (EU) endpoints on Bedrock carry a 10 % premium over global endpoints.
PRICES: dict[str, tuple[tuple[float, float, float], ...]] = {  # model: ((prompt up to, in, out), ...)
    "sonnet": ((float("inf"), 2.00, 10.00),),
    "haiku": ((100_000, 0.10, 0.50), (float("inf"), 0.50, 2.50)),
}
REGIONAL_PREMIUM = 1.10
BATCH_DISCOUNT = 0.50
USD_TO_EUR = 0.90  # assumption, not a quoted rate

# Which model family does each role; must match models/profiles.yaml (a test checks it).
PROFILES: dict[str, dict[str, str]] = {
    "economy": {
        "claims": "haiku",
        "summarize": "haiku",
        "compare": "haiku",
        "select": "haiku",
        "triage": "sonnet",
        "prepare": "haiku",
    },
    "quality": {
        "claims": "sonnet",
        "summarize": "sonnet",
        "compare": "sonnet",
        "triage": "sonnet",
        "prepare": "sonnet",
    },
}
DEFAULT_PROFILE = "economy"


@dataclass(frozen=True)
class Shape:
    """What one model writes and reads per unit, measured on the 60-document set."""

    claims_out_share: float  # claims written, as a share of the document read
    claims_out_max: float  # at most 40 claims per document
    landscape_in_per_doc: float  # summarize and compare read the claims
    landscape_out_per_doc: float
    triage_out: float
    prepare_in: float
    prepare_out: float


# Fitted on the 27 triage calls of scan 9db13d85 (input tokens against characters sent, r = 0.997):
CHARS_PER_TOKEN = 2.184  # Dutch document text with its passage markup, current tokenizer
TRIAGE_FIXED = 1_952  # tokens per triage call besides the passages: prompt, schema, wrapper
DOC_CHARS = {60: 10_693, 250: 10_927, 1_000: 10_829}  # average characters of a document in the set
DOC_TOKENS_60 = DOC_CHARS[60] / CHARS_PER_TOKEN
CLAIMS_FIXED = 7_128 - DOC_TOKENS_60  # 2,232 per document: prompt, topic list, schema, wrapper
MEASURED_DOCS = 60

SHAPES = {
    # scan 9db13d85: claims 3,555 out per document; summarize + compare 421,352 in, 39,748 out; triage
    # 22,034 out over 27 calls; prepare 39,856 in, 6,446 out over 21 calls
    "quality": Shape(3_555 / DOC_TOKENS_60, 40 * 111, 421_352 / 60, 39_748 / 60, 22_034 / 27, 39_856 / 21, 6_446 / 21),
    # scan cf7658cd: claims 480,187 out over 60 documents (Haiku writes about twice what Sonnet does, near
    # the cap of 40 claims); summarize + compare 480,272 in, 165,105 out; triage (Sonnet) 21,377 out over
    # 27 calls; prepare 41,140 in, 14,437 out over 20 calls
    "economy": Shape(
        480_187 / 60 / DOC_TOKENS_60, 8_400, 480_272 / 60, 165_105 / 60, 21_377 / 27, 41_140 / 20, 14_437 / 20
    ),
}

# Selection (economy): measured at 200 passages on the 60-document set, demo scope, scan b5e8e55d:
# select 68 calls, 3,203,725 tokens in, 121,595 out; triage after selection 27 calls, 466,970 in, 20,280
# out (17,295 per call, against 34,453 at 40 passages and about 116,500 at 200 without selection).
SELECT_SCAN = "b5e8e55d"
SELECT_KEEP = 24  # TRIAGE_SELECT_PASSAGES
SELECT_FIXED = (3_203_725 - 27 * 250_189 / CHARS_PER_TOKEN) / 68  # 1,640 per select call besides passages
SELECT_OUT = 121_595 / 68  # 1,788 per select call (the passage ids, with the model's own working)
SELECTED_CHARS = (466_970 / 27 - TRIAGE_FIXED) * CHARS_PER_TOKEN  # 33,500: the 24 kept passages are long ones
SELECT_CHUNK_CHARS = 120_000  # src/theauditflow/analysis/pipeline.py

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

# --- Rescan: 3 of 60 documents changed (5 %), one passage each, measured -----------------------------
# Share of each role's full-scan tokens a rescan paid for (cached answers cost nothing). Claims, summarize
# and compare from rescan 2548344a; select, triage and prepare from rescan fcca9c98, with the selection
# memory (the select role reads only new or changed passages). Full scan at 200 passages: claims 899,515,
# summarize + compare 645,377, select 3,325,320, triage 487,250, prepare 59,657 tokens.
RESCAN_SCAN = "2548344a, fcca9c98"
RESCAN_SHARE = {
    "claims": 43_473 / 899_515,  # 3 documents read again
    "landscape": 411_517 / 645_377,  # 11 of 20 topics touched by those documents
    "select": 97_892 / 3_325_320,  # 27 calls, only the changed passages
    "triage": 132_875 / 487_250,  # 7 of 27 requirements judged again
    "prepare": 13_206 / 59_657,
}
# Before the selection memory (rescan 2548344a): select 2,110,520 and triage 449,324 tokens (24 of 27
# requirements judged again), because a model choosing again chooses a little differently each time.

# --- Claims prompt claims-2 and the wider comparison (25 December 2026), measured ---------------------
# The scans above ran claims-1. claims-2 gives each claim an optional second topic, three topics were
# added, and the claims that fit no topic are compared as one more group. Measured on the ISO cloud and
# privacy set (9 documents), one claims-1 scan (a8cae4de) against the mean of five claims-2 scans: claims
# output 30,072 -> 38,915 tokens; summarize + compare 114,260 -> 141,612 in, 26,119 -> 36,458 out. The
# other roles did not change. Applied as factors to the shapes above.
CLAIMS2_OUT = 38_915 / 30_072
LANDSCAPE2_IN = 141_612 / 114_260
LANDSCAPE2_OUT = 36_458 / 26_119

# --- Extrapolated ------------------------------------------------------------------------------------
TOPICS = 20  # summarize and compare: one call per topic with statements (20 of 28 on this set)
PREPARE_SHARE = 21 / 27  # requirements not conform, measured on the demo scope
# Seconds per call at concurrency 3 on the development route, Sonnet scan 9db13d85 (phase duration /
# calls); triage scales with its input, the landscape with the documents.
SECONDS = {"claims": 6.6, "landscape_per_doc": (52 + 168) / MEASURED_DOCS, "triage": 2.3, "prepare": 1.3}
TRIAGE_MAX_PASSAGES = 200  # src/theauditflow/config.py

_PACKS = Path(__file__).resolve().parents[1] / "normpacks"
STANDARDS = {  # requirements per full pack, counted from the packs themselves
    "ISO/IEC 27001 (full pack)": len(load_pack(_PACKS, "iso27001-2022").requirements),
    "ISO 9001 (full pack)": len(load_pack(_PACKS, "iso9001-2015").requirements),
}
DEMO_SCOPE = 27  # 15 + 12 requirements

# --- The offers on the price page (EUR excl. VAT; tokens in millions) --------------------------------
# Lower-middle of the market to take share first (owner, 24 December 2026); see pricing-cost-model.md.
OFFERS = (  # name, price, period, tokens (M) per period
    ("Audit-prep scan", 595, "one-off", 75),
    ("Audit-ready", 69, "a month", 40),
    ("Audit-ready Plus", 149, "a month", 100),
    ("Top-up", 29, "one-off", 20),
    ("Allowance for consultants", 2_450, "one-off", 750),
    ("Large", 3_450, "a year", 1_500),
)
ADVICE_DAY = 1_150  # EUR, eight hours; the market's consultant day is EUR 800 to 1,500
HOSTING_PER_WORKSPACE_MONTH = 5  # EUR, an assumption: database, storage, backups, share of the cluster
LAUNCH_CUSTOMERS = 10  # the launch offer: advice hours free with a one-year subscription
LAUNCH_DAY_SHARE = {"Audit-ready": 0.5, "Audit-ready Plus": 1.0}  # half a day, or a whole day


@dataclass
class Tokens:
    tin: float = 0.0
    tout: float = 0.0
    calls: float = 0.0
    model: str = "sonnet"
    extra: dict[str, float] = field(default_factory=dict)

    def add(self, tin: float, tout: float, calls: float) -> None:
        self.tin += tin
        self.tout += tout
        self.calls += calls

    def usd(self, regional: bool = True, batch: bool = False, api: bool = True) -> float:
        """List price; `api` replaces the development route's wrapper by the API's tool prompt. The price
        step of a model is chosen by the average prompt per call."""
        if not self.calls:
            return 0.0
        tin = self.tin + (self.calls * (API_TOOL_PROMPT - CLI_WRAPPER) if api else 0)
        per_call = tin / self.calls
        _, p_in, p_out = next(t for t in PRICES[self.model] if per_call <= t[0])
        f = (REGIONAL_PREMIUM if regional else 1.0) * (BATCH_DISCOUNT if batch else 1.0)
        return f * (tin * p_in + self.tout * p_out) / 1e6


def scan(
    docs: int, requirements: int, max_passages: int = TRIAGE_MAX_PASSAGES, profile: str = DEFAULT_PROFILE
) -> dict[str, Tokens]:
    """Tokens per role for one full scan (no cached answers), as the development route counts them."""
    scope = "demo" if requirements == DEMO_SCOPE else "full"
    models = PROFILES[profile]
    sh = SHAPES[profile]
    roles = ("claims", "landscape", "select", "triage", "prepare")
    t = {
        r: Tokens(
            model=models["summarize" if r == "landscape" else r] if r != "select" or "select" in models else "haiku"
        )
        for r in roles
    }
    doc_tokens = DOC_CHARS[docs] / CHARS_PER_TOKEN
    claims_out = min(doc_tokens * sh.claims_out_share, sh.claims_out_max) * CLAIMS2_OUT
    t["claims"].add(docs * (doc_tokens + CLAIMS_FIXED), docs * claims_out, docs)
    t["landscape"].add(
        docs * sh.landscape_in_per_doc * LANDSCAPE2_IN, docs * sh.landscape_out_per_doc * LANDSCAPE2_OUT, 2 * TOPICS + 1
    )
    sent = SENT_CHARS[(docs, scope)][max_passages]
    if "select" in models and max_passages > SELECT_KEEP:
        chunks = -(-sent // SELECT_CHUNK_CHARS)
        t["select"].add(
            requirements * (sent / CHARS_PER_TOKEN + chunks * SELECT_FIXED),
            requirements * chunks * SELECT_OUT,
            requirements * chunks,
        )
        sent = SELECTED_CHARS
    t["triage"].add(requirements * (sent / CHARS_PER_TOKEN + TRIAGE_FIXED), requirements * sh.triage_out, requirements)
    prepared = requirements * PREPARE_SHARE
    t["prepare"].add(prepared * sh.prepare_in, prepared * sh.prepare_out, prepared)
    return t


def rescan(
    docs: int, requirements: int, max_passages: int = TRIAGE_MAX_PASSAGES, profile: str = DEFAULT_PROFILE
) -> dict[str, Tokens]:
    """A rescan with 5 % of the documents changed: each role's full-scan tokens times the measured share."""
    out = {}
    for role, v in scan(docs, requirements, max_passages, profile).items():
        f = RESCAN_SHARE[role]
        out[role] = Tokens(v.tin * f, v.tout * f, v.calls * f, v.model)
    return out


def seconds(docs: int, requirements: int, max_passages: int = TRIAGE_MAX_PASSAGES, concurrency: int = 3) -> float:
    """Duration on the Sonnet timings (scan 9db13d85); Haiku is faster per token, so this is on the safe side."""
    t = scan(docs, requirements, max_passages, "quality")
    measured_triage_call = 930_242 / 27
    s = (
        docs * SECONDS["claims"]
        + docs * SECONDS["landscape_per_doc"]
        + requirements * SECONDS["triage"] * (t["triage"].tin / requirements) / measured_triage_call
        + requirements * PREPARE_SHARE * SECONDS["prepare"]
    )
    return s * 3 / concurrency


def total_usd(t: dict[str, Tokens], batch: bool = False) -> float:
    return sum(v.usd(batch=batch) for v in t.values())


def total(t: dict[str, Tokens]) -> Tokens:
    s = Tokens()
    for v in t.values():
        s.add(v.tin, v.tout, v.calls)
    return s


def eur(usd: float) -> str:
    return f"EUR {usd * USD_TO_EUR:,.0f}" if usd >= 10 else f"EUR {usd * USD_TO_EUR:,.2f}"


def minutes(s: float) -> str:
    return f"{s / 60:,.0f} min" if s < 5_400 else f"{s / 3_600:,.1f} h"


def eur_per_million(docs: int = 250, profile: str = DEFAULT_PROFILE, rescans: bool = False) -> float:
    """What a million tokens costs on average, EU endpoint: in full scans (both full packs, default cap),
    or in rescans with 5 % changed, whose tokens lean more on the larger model."""
    t = (rescan if rescans else scan)(docs, sum(STANDARDS.values()), TRIAGE_MAX_PASSAGES, profile)
    s = total(t)
    return total_usd(t) * USD_TO_EUR / ((s.tin + s.tout) / 1e6)


def main() -> None:
    full = sum(STANDARDS.values())
    print(f"## Per role, 250 documents, both full packs ({full} requirements), 200 passages, API, EU endpoint\n")
    for profile in ("economy", "quality"):
        print(f"### {profile}\n")
        print("| Role | Model | Calls | Input tokens | Output tokens | USD |")
        print("|---|---|---|---|---|---|")
        t = scan(250, full, profile=profile)
        for role, v in t.items():
            if v.calls:
                print(f"| {role} | {v.model} | {v.calls:,.0f} | {v.tin:,.0f} | {v.tout:,.0f} | {v.usd():,.2f} |")
        s = total(t)
        print(f"| **total** | | {s.calls:,.0f} | {s.tin:,.0f} | {s.tout:,.0f} | {total_usd(t):,.2f} |\n")

    print("## Cost per scan (API, EU endpoint, no cached answers)\n")
    print(
        "| Documents | Scope | Profile | Tokens | Standard | Batch API | Rescan, 5 % changed "
        "| Duration (3 / 8 at once) |"
    )
    print("|---|---|---|---|---|---|---|---|")
    for docs in (250, 1_000):
        for scope_name, reqs in ((f"both full packs ({full})", full), ("demo scope (27)", DEMO_SCOPE)):
            for profile in ("economy", "quality"):
                t = scan(docs, reqs, profile=profile)
                s = total(t)
                r = rescan(docs, reqs, profile=profile)
                rs = total(r)
                dur = f"{minutes(seconds(docs, reqs))} / {minutes(seconds(docs, reqs, concurrency=8))}"
                print(
                    f"| {docs:,} | {scope_name} | {profile} | {(s.tin + s.tout) / 1e6:,.1f} M | {eur(total_usd(t))} | "
                    f"{eur(total_usd(t, batch=True))} | {(rs.tin + rs.tout) / 1e6:,.1f} M, {eur(total_usd(r))} "
                    f"| {dur} |"
                )

    full_rate, re_rate = eur_per_million(), eur_per_million(rescans=True)
    print(
        f"\n## Offers (EUR {full_rate:,.2f} per million tokens in full scans of 250 documents, "
        f"EUR {re_rate:,.2f} in rescans)\n"
    )
    print("| Offer | Price | Tokens | Model cost if all used: full scans / rescans only | Margin on model use |")
    print("|---|---|---|---|---|")
    for name, price, period, tokens in OFFERS:
        lo, hi = tokens * full_rate, tokens * re_rate
        print(
            f"| {name} | EUR {price:,} {period} | {tokens:,} M | EUR {lo:,.0f} / EUR {hi:,.0f} "
            f"| {1 - lo / price:.0%} / {1 - hi / price:.0%} |"
        )

    print("\n## Launch offer: advice hours free with a one-year subscription\n")
    print(
        "| Subscription, one year | Revenue | Model use: full scans / rescans only | Hosting | Left before the hours "
        "| Hours free, at list price | Left after them |"
    )
    print("|---|---|---|---|---|---|---|")
    days = 0.0
    for name, price, period, tokens in OFFERS:
        if period != "a month":
            continue
        share = LAUNCH_DAY_SHARE[name]
        days += share
        rev, hosting, day = 12 * price, 12 * HOSTING_PER_WORKSPACE_MONTH, share * ADVICE_DAY
        lo, hi = 12 * tokens * full_rate, 12 * tokens * re_rate
        print(
            f"| {name} | EUR {rev:,} | EUR {lo:,.0f} / EUR {hi:,.0f} | EUR {hosting} | EUR {rev - hosting - hi:,.0f} "
            f"to {rev - hosting - lo:,.0f} | {8 * share:.0f} hours, EUR {day:,.0f} "
            f"| EUR {rev - hosting - hi - day:,.0f} to {rev - hosting - lo - day:,.0f} |"
        )
    print(f"\nAt most {LAUNCH_CUSTOMERS} launch customers: at most {LAUNCH_CUSTOMERS} advice days of the founder.")

    print("\n## Tokens per scan (as the provider counts them, development route)\n")
    for docs in (250, 1_000):
        s = total(scan(docs, full))
        r = total(rescan(docs, full))
        print(
            f"- {docs:,} documents, both full packs: {(s.tin + s.tout) / 1e6:,.1f} M; "
            f"rescan 5 %: {(r.tin + r.tout) / 1e6:,.1f} M"
        )


if __name__ == "__main__":
    main()
