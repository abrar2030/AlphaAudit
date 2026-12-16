#!/usr/bin/env bash
# Rerun the study into a temporary folder and compare it with results/.
#
# Usage: bash scripts/verify_results.sh [--tolerance X]
#
#   --tolerance X  relative tolerance for numbers (default 1e-6)
#
# Uses the cached prices, so it checks the code and not the data feed. Exits
# non-zero if any strategy metric or verdict differs. Power and history studies
# are not rerun.
set -euo pipefail
# shellcheck source=scripts/_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"

tolerance="1e-6"
while [ $# -gt 0 ]; do
  case "$1" in
    --tolerance) shift; tolerance="${1:?--tolerance needs a number}" ;;
    -h|--help) usage "${BASH_SOURCE[0]}"; exit 0 ;;
    *) fail "unknown option $1" ;;
  esac
  shift
done

use_venv
need alphaaudit
cd "$ROOT"
[ -f results/results.csv ] || fail "results/results.csv not found. Run alphaaudit study first."

fresh="$(mktemp -d)"
trap 'rm -rf "$fresh"' EXIT

say "rerunning the study"
alphaaudit --out "$fresh" study >/dev/null

say "comparing"
python - "$fresh" "$tolerance" <<'PY'
import sys
import pandas as pd

fresh, tolerance = sys.argv[1], float(sys.argv[2])
files = ("results", "attribution", "forecast_skill", "volatility_skill", "frontier")
bad = []
for name in files:
    old = pd.read_csv(f"results/{name}.csv")
    new = pd.read_csv(f"{fresh}/{name}.csv")
    if list(old.columns) != list(new.columns) or len(old) != len(new):
        bad.append(f"{name}: different shape")
        continue
    for column in old.columns:
        if pd.api.types.is_numeric_dtype(old[column]):
            same = ((old[column] - new[column]).abs()
                    <= tolerance * new[column].abs().clip(lower=1e-12)) | (
                old[column].isna() & new[column].isna())
            if not same.all():
                bad.append(f"{name}.{column}")
        elif not old[column].equals(new[column]):
            bad.append(f"{name}.{column}")
if bad:
    print("differences:", ", ".join(bad))
    sys.exit(1)
print(f"results match within {tolerance:g}")
PY
