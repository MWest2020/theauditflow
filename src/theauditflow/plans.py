"""Plans and the token budget per scan.

A workspace is on one plan, set by the operator (`theauditflow plan`), never by its members. The plan
gives the token budget of every scan the workspace starts, a guard against a runaway scan; an operator
may set a budget for one workspace instead. What an offer may use across all its scans is its token
allowance (src/theauditflow/allowance.py); a scan's budget is the smaller of the two. The plans follow
the price page (`site-src/*/price*.html`); the default budgets come from the cost model
(`docs/reference/pricing-cost-model.md`, `scripts/cost_model.py`): a scan at the document size the
offer is sized for, against two full standards, with margin.

Resolution, first match wins:

1. the workspace's own budget (`workspace.token_budget`), set by the operator;
2. the deployment's budget for the plan (`PLAN_TOKEN_BUDGETS=scan_included=40000000,...`);
3. the built-in default of the plan below;
4. for `trial`, which has no built-in number: `TOKEN_BUDGET`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import StrEnum

from theauditflow.db import Database


class Plan(StrEnum):
    TRIAL = "trial"  # the demo workspace and new workspaces until the operator picks a plan
    OPEN_SOURCE = "open_source"  # run it yourself, own key
    OWN_KEY = "own_key"  # as a service, the customer's own key
    CONSULTANCY = "consultancy"  # a scan plus a day of consultancy
    SCAN_INCLUDED = "scan_included"  # the audit-prep scan: a one-off token allowance, model use included
    SAAS_INCLUDED = "saas_included"  # Audit-ready and Audit-ready Plus: a monthly token allowance
    ENTERPRISE = "enterprise"  # more documents or standards, by agreement


@dataclass(frozen=True)
class PlanInfo:
    documents: int | None  # the document limit the price page names (None: no limit named)
    token_budget: int | None  # built-in default per scan (None: TOKEN_BUDGET)


# Budgets: the cost model's tokens for a full scan at the document size the offer is sized for, two
# full packs (176 requirements; 173 when measured), TRIAGE_MAX_PASSAGES=200, default profile, as the provider counts
# them (34.6 million at 250 documents, 61.0 million at 1,000; measured 2026-12-24), plus about 25 %.
# Own-key plans pay their own model use; their budget only guards against a runaway scan, at the
# enterprise size.
PLANS: dict[Plan, PlanInfo] = {
    Plan.TRIAL: PlanInfo(None, None),
    Plan.OPEN_SOURCE: PlanInfo(None, 150_000_000),
    Plan.OWN_KEY: PlanInfo(None, 150_000_000),
    Plan.CONSULTANCY: PlanInfo(250, 45_000_000),
    Plan.SCAN_INCLUDED: PlanInfo(250, 45_000_000),
    Plan.SAAS_INCLUDED: PlanInfo(1_000, 80_000_000),
    Plan.ENTERPRISE: PlanInfo(None, 150_000_000),
}


def parse_plan_budgets(text: str) -> dict[Plan, int]:
    """`scan_included=40000000,saas_included=70000000` -> {Plan: tokens}. Raises ValueError."""
    out: dict[Plan, int] = {}
    for part in (p.strip() for p in text.split(",")):
        if not part:
            continue
        name, sep, value = part.partition("=")
        if not sep:
            raise ValueError(f"PLAN_TOKEN_BUDGETS: '{part}' is not plan=tokens")
        try:
            plan = Plan(name.strip())
        except ValueError:
            raise ValueError(f"PLAN_TOKEN_BUDGETS: unknown plan '{name.strip()}'") from None
        tokens = int(value.strip().replace("_", ""))
        if tokens < 1:
            raise ValueError(f"PLAN_TOKEN_BUDGETS: {plan} must be at least 1")
        out[plan] = tokens
    return out


def budget_for(plan: Plan, override: int | None, plan_budgets: dict[Plan, int], fallback: int) -> int:
    if override is not None:
        return override
    if plan in plan_budgets:
        return plan_budgets[plan]
    built_in = PLANS[plan].token_budget
    return built_in if built_in is not None else fallback


@dataclass(frozen=True)
class WorkspacePlan:
    plan: Plan
    token_budget: int | None  # the workspace's own budget, if the operator set one


def get_workspace_plan(db: Database, workspace_id: uuid.UUID) -> WorkspacePlan | None:
    with db.global_tx() as conn:
        row = conn.execute("select plan, token_budget from workspace where id = %s", [workspace_id]).fetchone()
    if row is None:
        return None
    return WorkspacePlan(Plan(row["plan"]), None if row["token_budget"] is None else int(row["token_budget"]))


def set_workspace_plan(db: Database, workspace_id: uuid.UUID, plan: Plan, token_budget: int | None) -> bool:
    """Operator only (CLI). Returns False when the workspace does not exist."""
    if token_budget is not None and token_budget < 1:
        raise ValueError("token budget must be at least 1")
    with db.global_tx() as conn:
        cur = conn.execute(
            "update workspace set plan = %s, token_budget = %s where id = %s", [str(plan), token_budget, workspace_id]
        )
        return cur.rowcount == 1
