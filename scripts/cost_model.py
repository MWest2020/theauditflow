"""Model cost per scan, from the evaluation of 2026-12-22 and the pipeline's own limits.

    uv run python scripts/cost_model.py            # the tables in docs/reference/pricing-cost-model.md

Every number that is an assumption is a named constant below, so the bands can be recomputed when an
assumption changes. Nothing here calls a model or reads a database.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- Prices (USD per million tokens), Claude API price list, read 2026-12-24 ------------------------
# https://platform.claude.com/docs/en/about-claude/pricing: Claude Sonnet 5.5 $2 input, $10 output;
# Batch API 50 % off; regional (EU) endpoints on Bedrock carry a 10 % premium over global endpoints.
PRICE_IN = 2.00
PRICE_OUT = 10.00
REGIONAL_PREMIUM = 1.10
BATCH_DISCOUNT = 0.50
USD_TO_EUR = 0.90  # assumption, not a quoted rate

# --- Measured on the synthetic set (eval-2026-12-22, run 1 and 2; request sizes with the gold provider)
EVAL_INPUT_TOKENS = (401_841 + 405_493) / 2
EVAL_OUTPUT_TOKENS = (39_528 + 40_047) / 2
EVAL_CALLS = 91
# Prompt plus schema per call, in tokens (characters of system prompt and JSON schema / CHARS_PER_TOKEN).
CHARS_PER_TOKEN = 2.7  # Dutch text and JSON, newer tokenizer; assumption checked against the eval totals
PROMPT_CHARS = {"claims": 2_224, "summarize": 1_008, "compare": 1_753, "triage": 3_343, "prepare": 1_311}
API_OVERHEAD = 300  # structured-output tool prompt per call on the API (286 tokens on Sonnet 5.5)

# --- Pipeline limits (src/theauditflow/config.py and extract/__init__.py) -----------------------------
TRIAGE_MAX_PASSAGES = 200  # candidate passages per requirement
PASSAGE_LIMIT_CHARS = 6_000  # a passage is consecutive blocks up to this size
TOPICS_WITH_CLAIMS = 20  # of 28 topics; 15 on the small synthetic set
MAX_OUTPUT = 4_000

# --- Assumptions about a real customer's documents -------------------------------------------------
DOC_TOKENS = 4_000  # an average policy or procedure: about 3,000 words, six pages
PASSAGE_TOKENS = 0.75 * PASSAGE_LIMIT_CHARS / CHARS_PER_TOKEN  # passages fill about three quarters
CLAIMS_OUT_SHARE = 0.15  # claims output as a share of the document read
SUMMARY_OUT_SHARE = 0.20
COMPARE_OUT_SHARE = 0.05
PREPARE_SHARE = 0.6  # share of requirements that are not covered and get actions and questions
PREPARE_IN, PREPARE_OUT = 900, 350

STANDARDS = {"ISO/IEC 27001 (full pack)": 120, "ISO 9001 (full pack)": 53}
DEMO_SCOPE = 27  # 15 + 12 requirements, the scope of the synthetic set


@dataclass
class Tokens:
    tin: float = 0.0
    tout: float = 0.0

    def add(self, tin: float, tout: float) -> None:
        self.tin += tin
        self.tout += tout

    def usd(self, regional: bool = True, batch: bool = False) -> float:
        f = (REGIONAL_PREMIUM if regional else 1.0) * (BATCH_DISCOUNT if batch else 1.0)
        return f * (self.tin * PRICE_IN + self.tout * PRICE_OUT) / 1e6


def prompt(role: str) -> float:
    return PROMPT_CHARS[role] / CHARS_PER_TOKEN + API_OVERHEAD


def scan(
    docs: int, requirements: int, doc_tokens: float = DOC_TOKENS, max_passages: int = TRIAGE_MAX_PASSAGES
) -> dict[str, Tokens]:
    """Tokens per role for one full scan (no cached answers)."""
    t = {r: Tokens() for r in PROMPT_CHARS}
    claims_out = min(doc_tokens * CLAIMS_OUT_SHARE, MAX_OUTPUT)
    t["claims"].add(docs * (doc_tokens + prompt("claims")), docs * claims_out)
    claim_text = docs * claims_out  # what summarize and compare read: the claims, per topic
    t["summarize"].add(claim_text + TOPICS_WITH_CLAIMS * prompt("summarize"), claim_text * SUMMARY_OUT_SHARE)
    t["compare"].add(claim_text + TOPICS_WITH_CLAIMS * prompt("compare"), claim_text * COMPARE_OUT_SHARE)
    corpus = docs * doc_tokens
    per_req = min(corpus, max_passages * PASSAGE_TOKENS) + prompt("triage")
    t["triage"].add(requirements * per_req, requirements * 450)
    prepared = requirements * PREPARE_SHARE
    t["prepare"].add(prepared * (PREPARE_IN + prompt("prepare")), prepared * PREPARE_OUT)
    return t


def total(t: dict[str, Tokens]) -> Tokens:
    s = Tokens()
    for v in t.values():
        s.add(v.tin, v.tout)
    return s


def eur(usd: float) -> str:
    return f"EUR {usd * USD_TO_EUR:,.0f}" if usd >= 10 else f"EUR {usd * USD_TO_EUR:,.2f}"


def main() -> None:
    full = sum(STANDARDS.values())
    m_in = EVAL_INPUT_TOKENS / EVAL_CALLS
    eval_usd = (EVAL_INPUT_TOKENS * PRICE_IN + EVAL_OUTPUT_TOKENS * PRICE_OUT) / 1e6
    print("## Measured\n")
    print(f"Eval scan: {EVAL_INPUT_TOKENS:,.0f} input and {EVAL_OUTPUT_TOKENS:,.0f} output tokens, {EVAL_CALLS} calls,")
    print(f"{m_in:,.0f} input tokens per call; at list price USD {eval_usd:.2f} ({eur(eval_usd)})")
    print("for 15 documents and 27 requirements.\n")

    print("## Per role, one scan of 250 documents, two standards (full packs)\n")
    print("| Role | Calls | Input tokens | Output tokens | USD (EU, standard) |")
    print("|---|---|---|---|---|")
    t = scan(250, full)
    calls = {"claims": 250, "summarize": TOPICS_WITH_CLAIMS, "compare": TOPICS_WITH_CLAIMS, "triage": full,
             "prepare": round(full * PREPARE_SHARE)}  # fmt: skip
    for role, v in t.items():
        print(f"| {role} | {calls[role]} | {v.tin:,.0f} | {v.tout:,.0f} | {v.usd():,.2f} |")
    s = total(t)
    print(f"| **total** | {sum(calls.values())} | {s.tin:,.0f} | {s.tout:,.0f} | {s.usd():,.2f} |\n")

    print("## Cost per scan\n")
    print("| Documents | Scope | Triage passages | Standard | Batch API | Per document | Per standard |")
    print("|---|---|---|---|---|---|---|")
    for docs in (250, 1_000):
        scopes = (("2 standards, full packs (173 req.)", full, 2), ("2 standards, demo scope (27)", DEMO_SCOPE, 2))
        for scope_name, reqs, n_std in scopes:
            for cap in (TRIAGE_MAX_PASSAGES, 40):
                s = total(scan(docs, reqs, max_passages=cap))
                std, bat = s.usd(), s.usd(batch=True)
                print(
                    f"| {docs:,} | {scope_name} | {cap} | {eur(std)} | {eur(bat)} | "
                    f"{eur(std / docs)} | {eur(std / n_std)} |"
                )
    print("\n## Sensitivity: average document size (250 documents, full packs, 200 passages)\n")
    print("| Tokens per document | Cost per scan |")
    print("|---|---|")
    for dt in (1_500, 4_000, 10_000):
        print(f"| {dt:,} | {eur(total(scan(250, full, doc_tokens=dt)).usd())} |")


if __name__ == "__main__":
    main()
