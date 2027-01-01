"""Token budget per plan and per workspace; the budget estimate; the real-size synthetic set."""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

from theauditflow import cli
from theauditflow.config import REPO_ROOT, ConfigError, Settings, get_settings
from theauditflow.connectors import configured_sources
from theauditflow.db import Database
from theauditflow.plans import PLANS, Plan, budget_for, get_workspace_plan, parse_plan_budgets, set_workspace_plan
from theauditflow.store import DEMO_WORKSPACE, seed, start_scan

FILES = REPO_ROOT / "eval/demo/documents/files"


def _script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "scripts" / f"{name}.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # dataclasses look their module up
    spec.loader.exec_module(mod)
    return mod


def test_parse_plan_budgets() -> None:
    assert parse_plan_budgets("") == {}
    assert parse_plan_budgets(" scan_included=90_000_000 , saas_included=1 ") == {
        Plan.SCAN_INCLUDED: 90_000_000,
        Plan.SAAS_INCLUDED: 1,
    }
    for bad in ("gold=5", "scan_included", "scan_included=0", "scan_included=lots"):
        with pytest.raises(ValueError):
            parse_plan_budgets(bad)


def test_bad_plan_budgets_stop_the_start(make_settings: Callable[..., Settings]) -> None:
    with pytest.raises(ConfigError, match="PLAN_TOKEN_BUDGETS"):
        make_settings(plan_token_budgets="platinum=5")


def test_resolution_order() -> None:
    overrides = {Plan.SCAN_INCLUDED: 7}
    assert budget_for(Plan.SCAN_INCLUDED, 5, overrides, 3) == 5  # the workspace's own budget first
    assert budget_for(Plan.SCAN_INCLUDED, None, overrides, 3) == 7  # then the deployment's, per plan
    assert budget_for(Plan.SAAS_INCLUDED, None, overrides, 3) == PLANS[Plan.SAAS_INCLUDED].token_budget
    assert budget_for(Plan.TRIAL, None, overrides, 3) == 3  # trial: TOKEN_BUDGET


def test_paid_plans_fit_a_real_scan_at_their_document_limit() -> None:
    # The default TOKEN_BUDGET (3 million) refused a real scan. Every plan with a document limit must
    # hold the cost model's full scan at that limit, two full packs, current triage cap.
    cm = _script("cost_model")
    full = sum(cm.STANDARDS.values())
    for plan, info in PLANS.items():
        if info.documents is None:
            continue
        t = cm.total(cm.scan(info.documents, full))
        assert info.token_budget is not None and info.token_budget >= 1.1 * (t.tin + t.tout), plan
    assert all(i.token_budget is None or i.token_budget > 3_000_000 for p, i in PLANS.items() if p is not Plan.TRIAL)


def _scan_budget(db: Database, settings: Settings) -> int:
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    scan_id = start_scan(db, DEMO_WORKSPACE, settings, audit, sources, "test", "fake")
    with db.tx(DEMO_WORKSPACE) as tx:
        row = tx.one("select token_budget from scan where workspace_id = %(ws)s and id = %(s)s", {"s": scan_id})
        tx.execute("update scan set state = 'failed' where workspace_id = %(ws)s and id = %(s)s", {"s": scan_id})
    assert row is not None
    return int(row["token_budget"])


def test_scan_takes_the_budget_of_the_workspace_plan(db: Database, make_settings: Callable[..., Settings]) -> None:
    settings = make_settings(
        data_mode="scan",
        folder_source_enabled=True,
        folder_source_path=f"{FILES / 'nextcloud'},{FILES / 'drive'}",
        token_budget=1234,
        plan_token_budgets="saas_included=99000000",
    )
    seed(db, settings, configured_sources(settings))
    wp = get_workspace_plan(db, DEMO_WORKSPACE)
    assert wp is not None and wp.plan is Plan.TRIAL and wp.token_budget is None
    assert _scan_budget(db, settings) == 1234  # trial: TOKEN_BUDGET

    assert set_workspace_plan(db, DEMO_WORKSPACE, Plan.SCAN_INCLUDED, None)
    assert _scan_budget(db, settings) == PLANS[Plan.SCAN_INCLUDED].token_budget

    assert set_workspace_plan(db, DEMO_WORKSPACE, Plan.SAAS_INCLUDED, None)
    assert _scan_budget(db, settings) == 99_000_000  # the deployment's budget for the plan

    assert set_workspace_plan(db, DEMO_WORKSPACE, Plan.SAAS_INCLUDED, 555)
    assert _scan_budget(db, settings) == 555  # the workspace's own budget

    with pytest.raises(ValueError):
        set_workspace_plan(db, DEMO_WORKSPACE, Plan.SAAS_INCLUDED, 0)


def test_plan_command(
    db: Database,
    make_settings: Callable[..., Settings],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    settings = make_settings()
    seed(db, settings, [])
    monkeypatch.setenv("DATABASE_URL", db.url)
    monkeypatch.setenv("DEMO_PASSWORD", "x" * 12)
    monkeypatch.setenv("SESSION_SECRET", "s" * 40)
    get_settings.cache_clear()
    try:
        ws = str(DEMO_WORKSPACE)
        assert cli.main(["plan", ws, "--set", "scan_included"]) == 0
        assert "plan scan_included" in capsys.readouterr().out
        assert cli.main(["plan", ws, "--token-budget", "40_000_000"]) == 0
        assert "40,000,000 (from the workspace)" in capsys.readouterr().out
        assert cli.main(["plan", ws, "--token-budget", "plan"]) == 0
        assert "(from the plan)" in capsys.readouterr().out
        assert cli.main(["plan", ws, "--set", "platinum"]) == 2
        assert cli.main(["plan", "00000000-0000-0000-0000-000000000009"]) == 1
    finally:
        get_settings.cache_clear()


def test_realsize_set_is_reproducible_and_real_size(tmp_path: Path) -> None:
    mod = _script("build_realsize_set")
    a = mod.build(tmp_path / "a", docs=24)
    b = mod.build(tmp_path / "b", docs=24)
    assert [p.read_bytes() for p in a] == [p.read_bytes() for p in b]
    tokens = [len(p.read_text(encoding="utf-8")) / mod.CHARS_PER_TOKEN for p in a]
    assert min(tokens) >= 1_900 and max(tokens) <= 8_500
    text = " ".join(p.read_text(encoding="utf-8") for p in a)
    assert "Kanaalzicht Demo B.V." in text
    # Nothing that reads as text addressed to a model (such passages are excluded from quotes).
    from theauditflow.extract import _ADDRESSES

    assert not _ADDRESSES.search(text)


def test_a_real_size_scan_estimate_fits_its_plan(tmp_path: Path) -> None:
    # The estimate before any call must not refuse a scan the plan is sold for: 250 documents of
    # the real-size synthetic set against both full packs at the default triage cap.
    from theauditflow.analysis import pipeline as pl
    from theauditflow.extract.text import extract_markdown, extract_text
    from theauditflow.packs.loader import load_packs
    from theauditflow.worker.scan import estimate_tokens, scope_items

    paths = _script("build_realsize_set").build(tmp_path / "set", docs=250)
    docs = []
    for f in paths:
        text = f.read_text(encoding="utf-8")
        ex = extract_markdown(text) if f.suffix == ".md" else extract_text(text)
        passages = tuple(pl.PassageRef(f.name, "v1", i, p.label, p.text, False) for i, p in enumerate(ex.passages))
        docs.append(pl.DocInput(id=f.name, name=f.name, media_type="text/markdown", passages=passages))
    packs = load_packs(REPO_ROOT / "normpacks")
    iso = {pid: p for pid, p in packs.items() if pid in ("iso27001-2022", "iso9001-2015")}
    full = scope_items(iso, {pid: [r.clause for r in p.requirements] for pid, p in iso.items()})
    assert len(full) == 176  # 123 + 53 since the 27001 pack split 9.2 and 9.3 (pack 1.1.0)
    estimate = estimate_tokens(
        docs,
        full,
        Settings.model_fields["triage_max_passages"].default,
        Settings.model_fields["triage_select_passages"].default,
    )
    budget = PLANS[Plan.SCAN_INCLUDED].token_budget
    assert budget is not None and 20_000_000 < estimate < budget, estimate


def test_the_cost_model_prices_the_models_the_profiles_use() -> None:
    import yaml

    cm = _script("cost_model")
    raw = yaml.safe_load((REPO_ROOT / "models/profiles.yaml").read_text(encoding="utf-8"))
    for name, roles in raw["profiles"].items():
        families = {role: next(f for f in cm.PRICES if f in model) for role, model in roles.items()}
        assert families == cm.PROFILES[name], name
    assert raw["default"] == cm.DEFAULT_PROFILE
