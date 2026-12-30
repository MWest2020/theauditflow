"""What model calls cost, per call, per scan and per month (openspec/changes/add-ingest-first).

Prices come from `models/prices.yaml` (USD per million tokens, tiers by prompt length, with their own prices
for prompt-cache reads and writes, and a factor for calls made in a batch). Only billed
providers cost money: `fake` calls nothing and `claude_cli` runs under the operator's subscription. The
month's billed total per provider is kept in the global table `model_spend` (amounts only, no tenant
content), so the monthly cap (`LLM_MONTHLY_BUDGET_USD`) is checked across workspaces without reading
tenant rows. The month is the calendar month in UTC.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from theauditflow.db import Database, Tx
from theauditflow.llm.port import PLAIN, Billing

BILLED_PROVIDERS = frozenset({"anthropic", "bedrock"})
MILLION = Decimal(1_000_000)
CENT_FRACTION = Decimal("0.000001")


@dataclass(frozen=True)
class Tier:
    up_to: int | None  # prompt tokens; None: no limit
    input: Decimal  # USD per million tokens
    output: Decimal
    cache_read: Decimal
    cache_write: Decimal  # five-minute entries
    cache_write_1h: Decimal


@dataclass(frozen=True)
class Prices:
    models: dict[str, tuple[Tier, ...]]
    batch: Decimal  # what a call in a batch costs, as a share of the direct price

    def tiers(self, model: str) -> tuple[Tier, ...]:
        """The model's tiers: an exact id, else the longest listed id the returned id starts with (dated
        ids), else the most expensive entry."""
        if model in self.models:
            return self.models[model]
        prefixes = [m for m in self.models if model.startswith(m)]
        if prefixes:
            return self.models[max(prefixes, key=len)]
        return max(self.models.values(), key=lambda ts: max(t.input + t.output for t in ts))

    def cost(self, model: str, input_tokens: int, output_tokens: int, billing: Billing = PLAIN) -> Decimal:
        """`input_tokens` is the whole prompt; it also picks the tier, cache reads and writes included."""
        tiers = self.tiers(model)
        tier = next((t for t in tiers if t.up_to is None or input_tokens <= t.up_to), tiers[-1])
        b = billing
        plain = input_tokens - b.cache_read - b.cache_write - b.cache_write_1h
        usd = (
            plain * tier.input
            + b.cache_read * tier.cache_read
            + b.cache_write * tier.cache_write
            + b.cache_write_1h * tier.cache_write_1h
            + output_tokens * tier.output
        ) / MILLION
        if b.batch:
            usd *= self.batch
        return usd.quantize(CENT_FRACTION, rounding=ROUND_HALF_UP)


def parse_prices(data: dict[str, Any]) -> Prices:
    models: dict[str, tuple[Tier, ...]] = {}
    for model, tiers in (data.get("models") or {}).items():
        parsed = tuple(
            Tier(
                int(t["up_to"]) if t.get("up_to") is not None else None,
                Decimal(str(t["input"])),
                Decimal(str(t["output"])),
                Decimal(str(t["cache_read"])),
                Decimal(str(t["cache_write"])),
                Decimal(str(t["cache_write_1h"])),
            )
            for t in tiers
        )
        if not parsed or parsed[-1].up_to is not None:
            raise ValueError(f"prices: the last tier of {model} must have no limit")
        models[str(model)] = parsed
    if not models:
        raise ValueError("prices: no model listed")
    return Prices(models, Decimal(str(data["batch"])))


@cache
def load_prices(path: Path) -> Prices:
    return parse_prices(yaml.safe_load(path.read_text(encoding="utf-8")) or {})


def billed(provider: str) -> bool:
    return provider in BILLED_PROVIDERS


def month_start(at: datetime | None = None) -> date:
    at = at or datetime.now(UTC)
    return date(at.year, at.month, 1)


def add_call(tx: Tx, provider: str, usd: Decimal, input_tokens: int, output_tokens: int) -> None:
    """Add one billed call to the month's total, in the transaction that records the call."""
    tx.execute(
        "insert into model_spend (month, provider, usd, calls, input_tokens, output_tokens) "
        "values (%(m)s, %(p)s, %(u)s, 1, %(ti)s, %(to)s) on conflict (month, provider) do update set "
        "usd = model_spend.usd + excluded.usd, calls = model_spend.calls + 1, "
        "input_tokens = model_spend.input_tokens + excluded.input_tokens, "
        "output_tokens = model_spend.output_tokens + excluded.output_tokens, updated_at = now()",
        {"m": month_start(), "p": provider, "u": usd, "ti": input_tokens, "to": output_tokens},
    )


@dataclass(frozen=True)
class MonthSpend:
    month: date
    usd: Decimal
    calls: int
    input_tokens: int
    output_tokens: int


def month_spend(db: Database, month: date | None = None) -> MonthSpend:
    """The month's billed total over every billed provider."""
    m = month or month_start()
    with db.global_tx() as conn:
        row = conn.execute(
            "select coalesce(sum(usd), 0) as usd, coalesce(sum(calls), 0) as calls, "
            "coalesce(sum(input_tokens), 0) as tin, coalesce(sum(output_tokens), 0) as tout "
            "from model_spend where month = %s and provider = any(%s)",
            [m, sorted(BILLED_PROVIDERS)],
        ).fetchone()
    assert row is not None
    return MonthSpend(m, Decimal(row["usd"]), int(row["calls"]), int(row["tin"]), int(row["tout"]))


class MonthlyBudgetReached(Exception):
    def __init__(self, spent: Decimal, cap: Decimal) -> None:
        super().__init__(f"monthly model budget reached: USD {spent:.2f} of {cap:.2f}")
        self.spent, self.cap = spent, cap


def check_budget(db: Database, provider: str, cap_usd: float) -> None:
    """Refuse a new cloud scan or model step at or above the month's cap."""
    if not billed(provider):
        return
    spent = month_spend(db).usd
    cap = Decimal(str(cap_usd))
    if spent >= cap:
        raise MonthlyBudgetReached(spent, cap)


def scans_this_month(db: Database, month: date | None = None) -> list[dict[str, Any]]:
    """Scans with a billed cost that started in the month, in every workspace (operator report)."""
    m = month or month_start()
    nxt = date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    out: list[dict[str, Any]] = []
    for ws in db.workspace_ids():
        with db.tx(ws) as tx:
            out += tx.all(
                "select id, workspace_id, state, mode, provider, started_at, cost_usd, "
                "(select coalesce(sum(c.cache_read_tokens)::float / nullif(sum(c.input_tokens), 0), 0) from llm_call c "
                "where c.workspace_id = scan.workspace_id and c.scan_id = scan.id) as cache_read_share from scan "
                "where workspace_id = %(ws)s and cost_usd > 0 and started_at >= %(a)s and started_at < %(b)s "
                "order by started_at",
                {"a": m, "b": nxt},
            )
    return out


def report_line(db: Database, name: str, credit_usd: float, cap_usd: float, month: date | None = None) -> str:
    s = month_spend(db, month)
    scans = scans_this_month(db, s.month)
    return (
        f"{name} used USD {s.usd:.2f} of the USD {credit_usd:.0f} monthly credit in {s.month:%Y-%m} "
        f"(cap USD {cap_usd:.0f}; {len(scans)} {'scan' if len(scans) == 1 else 'scans'}, {s.calls} calls, "
        f"{s.input_tokens + s.output_tokens:,} tokens)"
    )
