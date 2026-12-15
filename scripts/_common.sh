#!/usr/bin/env bash
# Shared helpers, sourced by the other scripts. Not meant to be run directly.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export ROOT

say() { printf '\n==> %s\n' "$*"; }
fail() { printf 'error: %s\n' "$*" >&2; exit 1; }

# Print the leading comment block of a script as its usage text.
usage() {
  sed -n '2,/^$/p' "$1" | sed 's/^# \{0,1\}//'
}

# Use the project virtual environment when the tools are not already on the path.
use_venv() {
  if ! command -v alphaaudit >/dev/null 2>&1 && [ -f "$ROOT/.venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    . "$ROOT/.venv/bin/activate"
  fi
}

need() {
  command -v "$1" >/dev/null 2>&1 || fail "$1 is not installed. Run scripts/setup.sh --dev first."
}
