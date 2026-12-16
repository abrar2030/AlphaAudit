#!/usr/bin/env bash
# Run the same quality gates as continuous integration.
#
# Usage: bash scripts/check.sh [--fast] [--build]
#
#   --fast   skip coverage and stop at the first failing test
#   --build  also build the package and check its metadata
#
# Runs ruff, the formatter check, mypy and the test suite with a coverage floor.
set -euo pipefail
# shellcheck source=scripts/_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"

fast=0
build=0
while [ $# -gt 0 ]; do
  case "$1" in
    --fast) fast=1 ;;
    --build) build=1 ;;
    -h|--help) usage "${BASH_SOURCE[0]}"; exit 0 ;;
    *) fail "unknown option $1" ;;
  esac
  shift
done

use_venv
cd "$ROOT"
need ruff
need mypy
need pytest

say "lint"
ruff check .
say "format"
ruff format --check .
say "types"
mypy
say "tests"
if [ "$fast" -eq 1 ]; then
  pytest -q -x
else
  pytest -q --cov=alphaaudit --cov-report=term-missing
fi

if [ "$build" -eq 1 ]; then
  need twine
  say "package"
  rm -rf dist build
  python -m build
  twine check --strict dist/*
  rm -rf dist build
fi

say "all checks passed"
