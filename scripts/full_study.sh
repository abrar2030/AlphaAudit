#!/usr/bin/env bash
# Run the whole research pipeline and build the report.
#
# Usage: bash scripts/full_study.sh [--refresh] [--seeds N] [--histories N] [--jobs N]
#                              [--skip-power] [--skip-histories]
#
#   --refresh         download fresh prices first
#   --seeds N         trials per signal strength in the power study (default 100)
#   --histories N     alternate histories to simulate (default 100)
#   --jobs N          parallel workers (default: all cores)
#   --skip-power      leave out the power study
#   --skip-histories  leave out the alternate histories
#
# Order: prices, power study, alternate histories, then the study, so the report
# includes everything. Expect an hour or more on one core with the defaults.
set -euo pipefail
# shellcheck source=scripts/_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"

refresh=0
seeds=100
histories=100
jobs=-1
skip_power=0
skip_histories=0
while [ $# -gt 0 ]; do
  case "$1" in
    --refresh) refresh=1 ;;
    --seeds) shift; seeds="${1:?--seeds needs a number}" ;;
    --histories) shift; histories="${1:?--histories needs a number}" ;;
    --jobs) shift; jobs="${1:?--jobs needs a number}" ;;
    --skip-power) skip_power=1 ;;
    --skip-histories) skip_histories=1 ;;
    -h|--help) usage "${BASH_SOURCE[0]}"; exit 0 ;;
    *) fail "unknown option $1" ;;
  esac
  shift
done

use_venv
need alphaaudit
cd "$ROOT"

say "prices"
if [ "$refresh" -eq 1 ]; then alphaaudit data --refresh; else alphaaudit data; fi

if [ "$skip_power" -eq 0 ]; then
  say "power study ($seeds trials per strength)"
  alphaaudit power --seeds "$seeds" --jobs "$jobs"
fi
if [ "$skip_histories" -eq 0 ]; then
  say "alternate histories ($histories)"
  alphaaudit histories --count "$histories" --jobs "$jobs"
fi

say "study"
alphaaudit study

say "done"
echo "Report: results/report.html"
