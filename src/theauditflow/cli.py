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
    return json.dumps(create_app(settings).openapi(), indent=2, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="theauditflow")
    sub = parser.add_subparsers(dest="cmd", required=True)
    api = sub.add_parser("api", help="run the HTTP API")
    api.add_argument("--host", default="0.0.0.0")  # noqa: S104 - container listens on all interfaces
    api.add_argument("--port", type=int, default=8000)
    sub.add_parser("migrate", help="apply database migrations")
    oa = sub.add_parser("openapi", help="write or check openapi/openapi.json")
    oa.add_argument("--check", action="store_true")
    w = sub.add_parser("worker", help="run the scan worker (operator machine for claude_cli)")
    w.add_argument("--smoke", action="store_true", help="one call on a synthetic passage, then exit")
    pf = sub.add_parser("preflight", help="check and list every configured source (no content unless asked)")
    pf.add_argument("--fetch-sample", action="store_true", help="also read one document per source")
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
            print("migrate: no migrations yet (sample mode has no database)")
            return 0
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
            from theauditflow.connectors.preflight import preflight

            return preflight(build_connectors(SourceSettings()), fetch_sample=args.fetch_sample)
        if args.cmd == "worker":
            from theauditflow.worker.main import run

            return run(smoke=args.smoke)
    except ConfigError as exc:
        print(f"configuration error: {exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
