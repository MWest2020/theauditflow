"""Entrypoints: api, worker, migrate, openapi, preflight, and the operator's plan, pack, standard, scope and
delete."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from typing import Any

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
    sc.add_argument("--ingest", action="store_true", help="ingest only: read and extract, no model call")
    sc.add_argument("--model-step", metavar="SCAN_ID", default=None, help="start the model step of an ingested scan")
    sc.add_argument("--masking", choices=("on", "off"), default=None, help="this scan's masking choice")
    sp = sub.add_parser("spend", help="the month's billed model spend against the monthly credit (operator)")
    sp.add_argument("--month", default=None, metavar="YYYY-MM", help="another month than the current one")
    sp.add_argument("--scans", action="store_true", help="also list the month's scans with their cost")
    ev = sub.add_parser("eval", help="run the pipeline on the synthetic set and compare with the gold set")
    ev.add_argument("--runs", type=int, default=2)
    ev.add_argument("--out", type=Path, default=None, help="report path (default docs/reference/eval-<date>.md)")
    ev.add_argument("--dump", type=Path, default=None, help="also write each run's outcome as run-<n>.json here")
    ev.add_argument(
        "--cached", action="store_true", help="every run shares run 1's cache salt: a rescan of unchanged documents"
    )
    ev.add_argument(
        "--salt",
        default=None,
        help="reuse the cache salt of an earlier evaluation (its scans' started_by, eval:<salt>-<n>): every "
        "unchanged request is answered from the stored answers, a changed prompt is asked again",
    )
    ev.add_argument("--masking", choices=("on", "off"), default=None, help="every run's masking choice")
    ev.add_argument(
        "--batch",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="ask the model through the Message Batches API: half the price, a run takes hours instead of minutes "
        "(default with LLM_PROVIDER=anthropic; --no-batch for direct calls)",
    )
    pl = sub.add_parser("plan", help="show or set a workspace's plan and token budget per scan (operator)")
    pl.add_argument("workspace", help="workspace id")
    pl.add_argument("--set", dest="plan_name", default=None, help="the plan: " + ", ".join(_plan_names()))
    pl.add_argument(
        "--token-budget",
        default=None,
        help="this workspace's own budget per scan in tokens; 'plan' clears it (the plan's budget applies)",
    )
    al = sub.add_parser("allowance", help="show or grant a workspace's token allowance (operator)")
    al.add_argument("workspace", help="workspace id")
    al.add_argument("--grant", type=int, default=None, metavar="TOKENS", help="grant tokens now")
    al.add_argument("--kind", default="topup", help="scan (6 months), topup (12 months), refund, adjust")
    al.add_argument("--note", default="", help="why, e.g. the invoice or the failed scan")
    al.add_argument("--monthly", default=None, metavar="TOKENS|off", help="a subscription's allowance per month")
    pk = sub.add_parser("pack", help="list the norm packs, or check a new pack file before adding it (operator)")
    pk.add_argument("file", nargs="?", type=Path, help="a pack.yaml to check; without it, list every pack on disk")
    so = sub.add_parser("scope", help="show or set which requirements a workspace's audit covers (operator)")
    so.add_argument("workspace", help="workspace id")
    so.add_argument(
        "--set",
        dest="scope_items",
        nargs="+",
        default=None,
        metavar="PACK[:CLAUSE,CLAUSE...]",
        help="packs in scope; a pack id alone takes every requirement of that pack",
    )
    so.add_argument("--demo", action="store_true", help="go back to the demo scope")
    st = sub.add_parser("standard", help="a workspace's own standards: import, review, activate, delete")
    st.add_argument("workspace", help="workspace id")
    st.add_argument("action", choices=["list", "import", "show", "apply", "activate", "delete"])
    st.add_argument("target", nargs="?", default=None, help="import: the norm file; others: the standard id")
    st.add_argument("file", nargs="?", type=Path, default=None, help="apply: the reviewed YAML from `show --out`")
    st.add_argument("--name", default="", help="import: the standard's name (default: the document's title)")
    st.add_argument("--out", type=Path, default=None, help="show: write the list as YAML to review and edit")
    st.add_argument(
        "--licence-confirmed",
        action="store_true",
        help="activate: the organisation confirms its licence allows this use, including the model provider",
    )
    st.add_argument("--by", default="operator-cli", help="who made the change, for the record")
    dl = sub.add_parser("delete-workspace", help="delete every row of one workspace, on request (operator)")
    dl.add_argument("workspace", help="workspace id")
    dl.add_argument("--confirm", default=None, help="repeat the workspace id to delete; without it, only count")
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
            return _scan(args.run, args.ingest, args.model_step, args.masking)
        if args.cmd == "spend":
            return _spend(args.month, args.scans)
        if args.cmd == "eval":
            from theauditflow.config import get_settings
            from theauditflow.evaluation import main as evaluate

            return evaluate(
                get_settings(), args.runs, args.out, args.dump, args.cached, args.salt, args.masking, args.batch
            )
        if args.cmd == "plan":
            return _plan(args.workspace, args.plan_name, args.token_budget)
        if args.cmd == "allowance":
            return _allowance(args.workspace, args.grant, args.kind, args.note, args.monthly)
        if args.cmd == "pack":
            return _pack(args.file)
        if args.cmd == "scope":
            return _scope(args.workspace, args.scope_items, args.demo)
        if args.cmd == "standard":
            return _standard(args)
        if args.cmd == "delete-workspace":
            return _delete_workspace(args.workspace, args.confirm)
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


def _allowance(workspace: str, tokens: int | None, kind: str, note: str, monthly: str | None) -> int:
    import uuid

    from theauditflow.allowance import balance, grant, set_monthly
    from theauditflow.config import get_settings
    from theauditflow.db import Database

    settings = get_settings()
    if settings.database_url is None:
        print("allowance: DATABASE_URL is not set", file=sys.stderr)
        return 2
    try:
        ws = uuid.UUID(workspace)
    except ValueError:
        print(f"allowance: '{workspace}' is not a workspace id", file=sys.stderr)
        return 2
    db = Database(settings.database_url.get_secret_value())
    try:
        tokens_a_month = None if monthly in (None, "off") else int(monthly.replace("_", ""))
        if monthly is not None and not set_monthly(db, ws, tokens_a_month):
            print(f"allowance: no workspace {ws}", file=sys.stderr)
            return 1
        if tokens is not None:
            with db.tx(ws) as tx:
                grant(tx, kind, tokens, note)
    except ValueError as exc:
        print(f"allowance: {exc}", file=sys.stderr)
        return 2
    with db.tx(ws) as tx:
        b = balance(tx)
    if not b.metered:
        print(f"allowance: workspace {ws} has no allowance; only the per-scan budget of its plan applies")
        return 0
    print(f"allowance: workspace {ws}: {b.remaining:,} tokens left, {b.used:,} used")
    for g in b.grants:
        dates = f"granted {g.granted_at:%Y-%m-%d}, until {g.valid_until:%Y-%m-%d}"
        print(f"  {g.kind:8} {g.tokens:>14,} {dates}, left {g.left:,}")
    return 0


def _pack(file: Path | None) -> int:
    from theauditflow.config import get_settings
    from theauditflow.packs.loader import PackError, check_pack_file, load_packs

    if file is not None:
        pack, problems = check_pack_file(file)
        if pack is None:
            for p in problems:
                print(f"pack: {p}", file=sys.stderr)
            return 1
        print(f"pack: ok: {pack.id} {pack.version}, {pack.standard}, {len(pack.requirements)} requirements")
        return 0
    try:
        packs = load_packs(get_settings().normpack_dir)
    except PackError as exc:
        print(f"pack: {exc}", file=sys.stderr)
        return 1
    for pack in packs.values():
        print(f"{pack.id}\t{pack.version}\t{len(pack.requirements)} requirements\t{pack.standard}")
    return 0


def parse_scope(items: list[str], packs: dict[str, Any]) -> dict[str, list[str]]:
    """`iso27001-2022` (every requirement) or `iso27001-2022:5.2,A.5.1`, checked against the packs; clauses
    come back in pack order."""
    scope: dict[str, list[str]] = {}
    for item in items:
        pack_id, _, clauses = item.partition(":")
        if pack_id not in packs:
            raise ValueError(f"no pack {pack_id!r}; packs: {', '.join(packs)}")
        order = [r.clause for r in packs[pack_id].requirements]
        wanted = set(order) if not clauses else {c.strip() for c in clauses.split(",") if c.strip()}
        unknown = sorted(wanted - set(order))
        if unknown:
            raise ValueError(f"{pack_id} has no requirement {', '.join(unknown)}")
        scope[pack_id] = [c for c in order if c in wanted | set(scope.get(pack_id, []))]
    if not scope:
        raise ValueError("an empty scope")
    return scope


def _scope(workspace: str, items: list[str] | None, demo: bool) -> int:
    import uuid

    from theauditflow.config import get_settings
    from theauditflow.db import Database
    from theauditflow.own_standards import packs_for
    from theauditflow.packs.loader import load_packs
    from theauditflow.store import get_audit, set_scope

    settings = get_settings()
    if settings.database_url is None:
        print("scope: DATABASE_URL is not set", file=sys.stderr)
        return 2
    try:
        ws = uuid.UUID(workspace)
    except ValueError:
        print(f"scope: '{workspace}' is not a workspace id", file=sys.stderr)
        return 2
    db = Database(settings.database_url.get_secret_value())
    packs = packs_for(db, ws, load_packs(settings.normpack_dir))
    with db.tx(ws) as tx:
        try:
            if items is not None or demo:
                audit = set_scope(tx, parse_scope(items, packs) if items else None, settings.sample_dir)
            else:
                audit = get_audit(tx)
        except (ValueError, LookupError) as exc:
            print(f"scope: {exc}", file=sys.stderr)
            return 1
    for pack_id, clauses in audit.scope.items():
        total = len(packs[pack_id].requirements) if pack_id in packs else 0
        print(f"scope: {pack_id}: {len(clauses)} of {total} requirements")
    return 0


def _standard(args: argparse.Namespace) -> int:
    import uuid

    import yaml

    from theauditflow.config import get_settings
    from theauditflow.db import Database
    from theauditflow.own_standards import (
        OwnStandardError,
        activate,
        create_draft,
        delete_standard,
        get_standard,
        list_standards,
        save_standard,
    )
    from theauditflow.packs.importer import DraftRequirement, ImportFailed, import_isolated

    settings = get_settings()
    if settings.database_url is None:
        print("standard: DATABASE_URL is not set", file=sys.stderr)
        return 2
    try:
        ws = uuid.UUID(args.workspace)
    except ValueError:
        print(f"standard: '{args.workspace}' is not a workspace id", file=sys.stderr)
        return 2
    if args.action != "list" and not args.target:
        print(
            f"standard: {args.action} needs {'a file' if args.action == 'import' else 'a standard id'}", file=sys.stderr
        )
        return 2
    db = Database(settings.database_url.get_secret_value())
    try:
        with db.tx(ws) as tx:
            if args.action == "list":
                for x in list_standards(tx):
                    on = sum(1 for r in x.requirements if r.included)
                    print(f"{x.id}\t{x.status}\trevision {x.revision}\t{on} of {len(x.requirements)} on\t{x.name}")
                return 0
            if args.action == "import":
                path = Path(args.target)
                result = import_isolated(path.name, "", path.read_bytes())
                got = create_draft(tx, result, args.name, args.by, path.name)
                print(f"standard: {got.id} draft, {len(got.requirements)} requirements read from {path.name}")
                for note in result.notes:
                    print(f"standard: note: {note}")
                print(f"standard: review with `theauditflow standard {ws} show {got.id} --out <file.yaml>`")
                return 0
            if args.action == "show":
                found = get_standard(tx, args.target)
                if found is None:
                    raise OwnStandardError("standard_not_found", f"no standard {args.target}")
                doc = {
                    "id": found.id,
                    "name": found.name,
                    "short_name": found.short_name,
                    "revision": found.revision,
                    "requirements": [
                        {
                            "clause": r.clause,
                            "theme": r.theme,
                            "label": r.label,
                            "text": r.text,
                            "documented_information_required": r.documented_information_required,
                            "included": r.included,
                        }
                        for r in found.requirements
                    ],
                }
                text = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=110)
                if args.out:
                    args.out.write_text(text, encoding="utf-8")
                    print(f"standard: {found.id} written to {args.out}; edit it, then `apply {found.id} {args.out}`")
                else:
                    print(text, end="")
                return 0
            if args.action == "apply":
                if args.file is None:
                    print("standard: apply needs the reviewed YAML file", file=sys.stderr)
                    return 2
                doc = yaml.safe_load(args.file.read_text(encoding="utf-8"))
                reqs = [
                    DraftRequirement(
                        str(r["clause"]),
                        str(r["theme"]),
                        str(r["label"]),
                        str(r["text"]),
                        bool(r.get("documented_information_required", False)),
                        bool(r.get("included", True)),
                    )
                    for r in doc["requirements"]
                ]
                got = save_standard(
                    tx, args.target, str(doc["name"]), str(doc["short_name"]), reqs, args.by, int(doc["revision"])
                )
                print(f"standard: {got.id} saved as revision {got.revision}")
                return 0
            if args.action == "activate":
                found = get_standard(tx, args.target)
                rev = found.revision if found else 0
                got = activate(tx, args.target, args.by, args.licence_confirmed, rev)
                print(f"standard: {got.id} active; add it to the scope with `theauditflow scope {ws} --set {got.id}`")
                return 0
            delete_standard(tx, args.target)
            print(f"standard: {args.target} deleted")
            return 0
    except (ImportFailed, OwnStandardError) as exc:
        print(f"standard: {exc.code}: {exc.detail}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"standard: {exc}", file=sys.stderr)
        return 1


def _delete_workspace(workspace: str, confirm: str | None) -> int:
    import uuid

    from theauditflow.config import get_settings
    from theauditflow.db import Database
    from theauditflow.store import delete_workspace

    settings = get_settings()
    if settings.database_url is None:
        print("delete-workspace: DATABASE_URL is not set", file=sys.stderr)
        return 2
    try:
        ws = uuid.UUID(workspace)
    except ValueError:
        print(f"delete-workspace: '{workspace}' is not a workspace id", file=sys.stderr)
        return 2
    db = Database(settings.database_url.get_secret_value())
    counts = delete_workspace(db, ws, really=confirm == str(ws))
    total = sum(counts.values())
    for table, n in counts.items():
        if n:
            print(f"delete-workspace: {table}: {n}")
    if confirm != str(ws):
        print(f"delete-workspace: {total} rows would be deleted; repeat the id with --confirm to delete them")
        return 0
    print(f"delete-workspace: deleted {total} rows of workspace {ws}")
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


def _scan(run: bool, ingest: bool = False, model_step: str | None = None, masking: str | None = None) -> int:
    from theauditflow.config import LlmProviderKind, get_settings
    from theauditflow.connectors import configured_sources
    from theauditflow.db import Database
    from theauditflow.llm.select import provider_from_settings
    from theauditflow.packs.loader import load_packs
    from theauditflow.store import (
        DEMO_WORKSPACE,
        ActiveScan,
        AllowanceExhausted,
        ScanRefused,
        request_model_step,
        seed,
        start_scan,
    )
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
        if model_step:
            scan_id = uuid.UUID(model_step)
            request_model_step(db, DEMO_WORKSPACE, settings, scan_id, "operator-cli", masking)
            print(f"scan: {scan_id} model step queued (provider {label}, masking {masking or 'workspace'})")
        else:
            mode = "ingest" if ingest else "full"
            scan_id = start_scan(
                db, DEMO_WORKSPACE, settings, audit, sources, "operator-cli", label, mode=mode, masking_choice=masking
            )
            print(f"scan: {scan_id} queued ({len(sources)} sources, provider {label}, mode {mode})", flush=True)
    except ActiveScan as exc:
        print(f"scan: scan {exc.scan_id} is still running", file=sys.stderr)
        return 1
    except ScanRefused as exc:
        print(f"scan: refused ({exc.code}): {exc.detail}", file=sys.stderr)
        return 1
    except LookupError:
        print(f"scan: no scan {model_step}", file=sys.stderr)
        return 1
    except AllowanceExhausted:
        print("scan: the token allowance is used up (theauditflow allowance)", file=sys.stderr)
        return 1
    if not run:
        return 0
    drain(db, settings, provider_from_settings(settings), load_packs(settings.normpack_dir), sources, "cli")
    state = wait_idle(db, DEMO_WORKSPACE, scan_id, timeout_s=5)
    print(f"scan: {scan_id} {state}")
    return 0 if state in ("succeeded", "partial", "ingested") else 1


def _spend(month: str | None, scans: bool) -> int:
    from datetime import date

    from theauditflow.config import get_settings
    from theauditflow.db import Database
    from theauditflow.spend import report_line, scans_this_month

    settings = get_settings()
    if settings.database_url is None:
        print("spend: DATABASE_URL is not set", file=sys.stderr)
        return 2
    db = Database(settings.database_url.get_secret_value())
    m = date.fromisoformat(f"{month}-01") if month else None
    print(report_line(db, settings.display_name, settings.llm_monthly_credit_usd, settings.llm_monthly_budget_usd, m))
    if scans:
        for r in scans_this_month(db, m):
            print(
                f"  {r['started_at']:%Y-%m-%d %H:%M} {r['id']} {r['mode']} {r['state']} USD {r['cost_usd']:.4f}, "
                f"{r['cache_read_share']:.0%} of the input read from the prompt cache"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
