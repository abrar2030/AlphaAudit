#!/usr/bin/env bash
# Create a virtual environment and install AlphaAudit into it.
#
# Usage: bash scripts/setup.sh [--dev] [--venv PATH]
#
#   --dev        also install the development tools (ruff, mypy, pytest, build)
#   --venv PATH  where to create the environment (default: .venv)
#
# Needs Python 3.11 or newer. Set PYTHON to choose the interpreter.
set -euo pipefail
# shellcheck source=scripts/_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"

dev=0
venv="$ROOT/.venv"
while [ $# -gt 0 ]; do
  case "$1" in
    --dev) dev=1 ;;
    --venv) shift; venv="${1:?--venv needs a path}" ;;
    -h|--help) usage "${BASH_SOURCE[0]}"; exit 0 ;;
    *) fail "unknown option $1" ;;
  esac
  shift
done

python="${PYTHON:-python3}"
need "$python"
"$python" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
  || fail "Python 3.11 or newer is required"

say "creating $venv"
"$python" -m venv "$venv"
pip="$venv/bin/pip"
[ -x "$pip" ] || pip="$venv/Scripts/pip"

requirements="$ROOT/infrastructure/requirements.txt"
[ "$dev" -eq 1 ] && requirements="$ROOT/infrastructure/requirements-dev.txt"

say "installing dependencies"
"$pip" install --upgrade pip
"$pip" install -r "$requirements"
"$pip" install -e "$ROOT" --no-deps

say "done"
echo "Activate with: source ${venv#"$ROOT"/}/bin/activate"
