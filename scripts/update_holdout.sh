#!/usr/bin/env bash
# Download newer prices and score the months that arrived after the freeze.
#
# Usage: bash scripts/update_holdout.sh [--end YYYY-MM-DD] [--freeze]
#
#   --end DATE  exclusive end date of the download (default: today)
#   --freeze    create the freeze record first if none exists yet
#
# An existing freeze record is never replaced. The current month is ignored
# until it is complete.
set -euo pipefail
# shellcheck source=scripts/_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"

end=""
freeze=0
while [ $# -gt 0 ]; do
  case "$1" in
    --end) shift; end="${1:?--end needs a date}" ;;
    --freeze) freeze=1 ;;
    -h|--help) usage "${BASH_SOURCE[0]}"; exit 0 ;;
    *) fail "unknown option $1" ;;
  esac
  shift
done

use_venv
need alphaaudit
cd "$ROOT"

if [ "$freeze" -eq 1 ] && [ ! -f results/freeze.json ]; then
  say "no freeze record, creating one from the cached prices"
  alphaaudit freeze
fi
[ -f results/freeze.json ] || fail "no freeze record. Run alphaaudit freeze, or pass --freeze."

say "prices"
if [ -n "$end" ]; then alphaaudit data --refresh --end "$end"; else alphaaudit data --refresh; fi

say "holdout"
alphaaudit holdout
