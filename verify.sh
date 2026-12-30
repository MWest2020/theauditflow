#!/usr/bin/env bash
# Every check this repository has; CI runs exactly this script.
set -euo pipefail
cd "$(dirname "$0")"
export OPENSPEC_TELEMETRY=0

echo "== specs and docs"
npx --yes @fission-ai/openspec@1.13.1 validate --all --strict --no-interactive
python3 scripts/check_docs.py

echo "== web: call check, types, generated client drift, build"
(cd web && npm ci --no-audit --no-fund --silent && npm run --silent check)

echo "== python: lint, format, types, tests, OpenAPI drift"
if ! command -v uv >/dev/null 2>&1; then
  pipx install uv >/dev/null 2>&1 || python3 -m pip install --user --break-system-packages uv >/dev/null
  export PATH="$HOME/.local/bin:$PATH"
fi
uv sync --frozen --quiet

# Tests need PostgreSQL. Without TEST_DATABASE_URL a throwaway server is started from the local
# PostgreSQL binaries (installed on the CI runner image) and removed at exit.
if [ -z "${TEST_DATABASE_URL:-}" ]; then
  PGBIN="$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1)"
  [ -n "$PGBIN" ] || PGBIN="$(dirname "$(command -v initdb 2>/dev/null || echo /nonexistent/initdb)")"
  [ -x "$PGBIN/initdb" ] || { echo "verify: PostgreSQL binaries not found; set TEST_DATABASE_URL"; exit 1; }
  PGTMP="$(mktemp -d)"
  PGPORT="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
  "$PGBIN/initdb" -D "$PGTMP/data" -U verify --auth=trust -E UTF8 >/dev/null
  "$PGBIN/pg_ctl" -D "$PGTMP/data" -l "$PGTMP/log" -w -o "-p $PGPORT -k $PGTMP -c listen_addresses=127.0.0.1 -c fsync=off -c shared_buffers=32MB" start >/dev/null
  trap '"$PGBIN/pg_ctl" -D "$PGTMP/data" -m immediate stop >/dev/null 2>&1; rm -rf "$PGTMP"' EXIT
  export TEST_DATABASE_URL="postgresql://verify@127.0.0.1:$PGPORT/postgres"
fi
export REQUIRE_DB=1
uv run ruff check .
uv run ruff format --check .
uv run mypy
# The browser test drives the page built above.
uv run playwright install --only-shell chromium
uv run pytest
uv run theauditflow openapi --check

echo "== deployment manifests"
uv run python scripts/check_manifests.py

echo "verify: ok"
