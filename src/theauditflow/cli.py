"""Entrypoints: api, worker, migrate, openapi, preflight."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from theauditflow.config import REPO_ROOT, ConfigError

OPENAPI_PATH = REPO_ROOT / "openapi" / "openapi.json"


def _openapi_text() -> str:
    from theauditflow.api.app import create_app
    from theauditflow.config import Settings

    settings = Settings(demo_password="x" * 12, session_secret="x" * 32, web_dir=Path("/nonexistent"))
    return json.dumps(create_app(settings, schema_only=True).openapi(), indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="theauditflow")
    sub = parser.add_subparsers(dest="cmd", required=True)
    api = sub.add_parser("api", help="run the HTTP API")
    api.add_argument("--host", default="0.0.0.0")  # noqa: S104 - container listens on all interfaces
    api.add_argument("--port", type=int, default=8000)
    sub.add_parser("migrate", help="apply database migrations and seed the demo workspace")
    sc = sub.add_parser("scan", help="start a scan of the configured sources (operator)")
    sc.add_argument("--run", action="store_true", help="also run it in this process until it ends")
    ev = sub.add_parser("eval", help="run the pipeline on the synthetic set and compare with the gold set")
    ev.add_argument("--runs", type=int, default=2)
    ev.add_argument("--out", type=Path, default=None, help="report path (default docs/reference/eval-<date>.md)")
    pl = sub.add_parser("plan", help="show or set a workspace's plan and token budget per scan (operator)")
    pl.add_argument("workspace", help="workspace id")
    pl.add_argument("--set", dest="plan_name", default=None, help="the plan: " + ", ".join(_plan_names()))
    pl.add_argument(
        "--token-budget",
        default=None,
        help="this workspace's own budget per scan in tokens; 'plan' clears it (the plan's budget applies)",
    )
    oa = sub.add_parser("openapi", help="write or check openapi/openapi.json")
    oa.add_argument("--check", action="store_true")
    w = sub.add_parser("worker", help="run the scan worker (operator machine for claude_cli)")
    w.add_argument("--smoke", action="store_true", help="one call on a synthetic passage, then exit")
    pf = sub.add_parser("preflight", help="check and list every configured source (no content unless asked)")
    pf.add_argument("--fetch-sample", action="store_true", help="also read one document per source")
    pf.add_argument(
        "--expect",
        type=Path,
        nargs="?",
        const=REPO_ROOT / "eval" / "demo" / "expected.yaml",
        default=None,
        help="also check that each source lists exactly its files in this expected.yaml (default: the demo set)",
    )
    args = parser.parse_args(argv)

    try:
        if args.cmd == "api":
            import uvicorn

            from theauditflow.api.app import create_app

            uvicorn.run(
                create_app(),
                host=args.host,
                port=args.port,
                proxy_headers=True,
                forwarded_allow_ips="*",
                server_header=False,
            )
            return 0
        if args.cmd == "migrate":
            return _migrate()
        if args.cmd == "scan":
            return _scan(run=args.run)
        if args.cmd == "eval":
            from theauditflow.config import get_settings
            from theauditflow.evaluation import main as evaluate

            return evaluate(get_settings(), args.runs, args.out)
        if args.cmd == "plan":
            return _plan(args.workspace, args.plan_name, args.token_budget)
        if args.cmd == "openapi":
            text = _openapi_text()
            if args.check:
                if not OPENAPI_PATH.exists() or OPENAPI_PATH.read_text(encoding="utf-8") != text:
                    print("openapi/openapi.json is stale: run `uv run theauditflow openapi`", file=sys.stderr)
                    return 1
                print("openapi: ok")
                return 0
            OPENAPI_PATH.write_text(text, encoding="utf-8")
            return 0
        if args.cmd == "preflight":
            from theauditflow.config import SourceSettings
            from theauditflow.connectors import build_connectors
            from theauditflow.connectors.preflight import expected_files, preflight

            expected = expected_files(args.expect) if args.expect is not None else None
            return preflight(build_connectors(SourceSettings()), fetch_sample=args.fetch_sample, expected=expected)
        if args.cmd == "worker":
            from theauditflow.worker.main import run

            return run(smoke=args.smoke)
    except ConfigError as exc:
        print(f"configuration error: {exc}", file=sys.stderr)
        return 2
    return 1


def _plan_names() -> list[str]:
    from theauditflow.plans import Plan

    return [str(p) for p in Plan]


def _plan(workspace: str, plan_name: str | None, token_budget: str | None) -> int:
    import uuid

    from theauditflow.config import get_settings
    from theauditflow.db import Database
    from theauditflow.plans import Plan, budget_for, get_workspace_plan, set_workspace_plan

    settings = get_settings()
    if settings.database_url is None:
        print("plan: DATABASE_URL is not set", file=sys.stderr)
        return 2
    try:
        ws = uuid.UUID(workspace)
    except ValueError:
        print(f"plan: '{workspace}' is not a workspace id", file=sys.stderr)
        return 2
    db = Database(settings.database_url.get_secret_value())
    current = get_workspace_plan(db, ws)
    if current is None:
        print(f"plan: no workspace {ws}", file=sys.stderr)
        return 1
    if plan_name is not None or token_budget is not None:
        try:
            plan = Plan(plan_name) if plan_name is not None else current.plan
            if token_budget is None:
                own = current.token_budget
            elif token_budget == "plan":  # noqa: S105 - a keyword, not a secret
                own = None
            else:
                own = int(token_budget.replace("_", ""))
            set_workspace_plan(db, ws, plan, own)
        except ValueError as exc:
            print(f"plan: {exc}", file=sys.stderr)
            return 2
        current = get_workspace_plan(db, ws)
        assert current is not None
    effective = budget_for(current.plan, current.token_budget, settings.plan_budgets(), settings.token_budget)
    source = "workspace" if current.token_budget is not None else "plan"
    print(f"plan: workspace {ws}: plan {current.plan}, token budget per scan {effective:,} (from the {source})")
    return 0


def _migrate() -> int:
    from theauditflow.config import get_settings
    from theauditflow.connectors import configured_sources
    from theauditflow.db import Database, app_role_of, database_owned_by, migrate
    from theauditflow.store import seed

    settings = get_settings()
    if settings.database_url is None:
        print("migrate: DATABASE_URL is not set; nothing to do (sample mode keeps decisions in memory)")
        return 0
    app_url = settings.database_url.get_secret_value()
    # With MIGRATION_DATABASE_URL the schema belongs to that role and the app's role (the user in
    # DATABASE_URL) gets row access only; without it the app's role owns everything (local use).
    if settings.migration_database_url is not None:
        db = Database(settings.migration_database_url.get_secret_value())
        app_role = app_role_of(app_url)
    else:
        db, app_role = Database(app_url), None
    applied = migrate(db, app_role)
    seed(db, settings, configured_sources(settings))
    owner = f"; row access granted to {app_role}" if app_role else ""
    if app_role and database_owned_by(db, app_role):
        print(f"migrate: warning: the database still belongs to {app_role}; make the migration role its owner")
    print(f"migrate: applied {len(applied)} migration(s){': ' + ', '.join(applied) if applied else ''}; seeded{owner}")
    return 0


def _scan(run: bool) -> int:
    from theauditflow.config import LlmProviderKind, get_settings
    from theauditflow.connectors import configured_sources
    from theauditflow.db import Database
    from theauditflow.llm.select import provider_from_settings
    from theauditflow.packs.loader import load_packs
    from theauditflow.store import DEMO_WORKSPACE, ActiveScan, seed, start_scan
    from theauditflow.worker.main import drain
    from theauditflow.worker.queue import wait_idle

    settings = get_settings()
    if settings.database_url is None:
        print("scan: DATABASE_URL is not set", file=sys.stderr)
        return 2
    db = Database(settings.database_url.get_secret_value())
    sources = configured_sources(settings)
    audit = seed(db, settings, sources)
    label = "fake" if settings.llm_provider is LlmProviderKind.FAKE else str(settings.llm_provider)
    try:
        scan_id = start_scan(db, DEMO_WORKSPACE, settings, audit, sources, "operator-cli", label)
    except ActiveScan as exc:
        print(f"scan: scan {exc.scan_id} is still running", file=sys.stderr)
        return 1
    print(f"scan: {scan_id} queued ({len(sources)} sources, provider {label})", flush=True)
    if not run:
        return 0
    drain(db, settings, provider_from_settings(settings), load_packs(settings.normpack_dir), sources, "cli")
    state = wait_idle(db, DEMO_WORKSPACE, scan_id, timeout_s=5)
    print(f"scan: {scan_id} {state}")
    return 0 if state in ("succeeded", "partial") else 1


if __name__ == "__main__":
    sys.exit(main())
