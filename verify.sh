#!/usr/bin/env bash
# Every check this repository has; CI runs exactly this script.
set -euo pipefail
cd "$(dirname "$0")"
export OPENSPEC_TELEMETRY=0
npx --yes @fission-ai/openspec@1.13.1 validate --all --strict --no-interactive
python3 scripts/check_docs.py
echo "verify: ok"
