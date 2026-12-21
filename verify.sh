#!/usr/bin/env bash
# Every check this repository has; CI runs exactly this script.
set -euo pipefail
cd "$(dirname "$0")"
export OPENSPEC_TELEMETRY=0

echo "== specs and docs"
npx --yes @fission-ai/openspec@1.13.1 validate --all --strict --no-interactive
python3 scripts/check_docs.py

echo "== python: lint, format, types, tests, OpenAPI drift"
if ! command -v uv >/dev/null 2>&1; then
  pipx install uv >/dev/null 2>&1 || python3 -m pip install --user --break-system-packages uv >/dev/null
  export PATH="$HOME/.local/bin:$PATH"
fi
uv sync --frozen --quiet
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run theauditflow openapi --check

echo "== web: call check, types, generated client drift, build"
(cd web && npm ci --no-audit --no-fund --silent && npm run --silent check)

echo "== deployment manifests"
uv run python scripts/check_manifests.py

echo "verify: ok"
