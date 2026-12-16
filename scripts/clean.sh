#!/usr/bin/env bash
# Remove caches and build output.
#
# Usage: bash scripts/clean.sh [--results] [--venv]
#
#   --results  also delete generated files in results/ (freeze.json is kept)
#   --venv     also delete the .venv environment
#
# Downloaded prices in data/raw are never touched.
set -euo pipefail
# shellcheck source=scripts/_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"

results=0
venv=0
while [ $# -gt 0 ]; do
  case "$1" in
    --results) results=1 ;;
    --venv) venv=1 ;;
    -h|--help) usage "${BASH_SOURCE[0]}"; exit 0 ;;
    *) fail "unknown option $1" ;;
  esac
  shift
done

cd "$ROOT"
rm -rf dist build .pytest_cache .mypy_cache .ruff_cache .coverage coverage.xml
find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
find . -name '*.egg-info' -type d -prune -exec rm -rf {} + 2>/dev/null || true

if [ "$results" -eq 1 ]; then
  find results -mindepth 1 ! -name freeze.json -delete 2>/dev/null || true
  say "results cleared, freeze.json kept"
fi
if [ "$venv" -eq 1 ]; then rm -rf .venv; fi
say "clean"
