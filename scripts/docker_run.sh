#!/usr/bin/env bash
# Run an alphaaudit command inside the Docker image.
#
# Usage: bash scripts/docker_run.sh [--rebuild] COMMAND [ARGS...]
#
#   --rebuild  rebuild the image even if it exists
#
# Example: bash scripts/docker_run.sh study
#
# Mounts data/ and results/ from the repository so downloads and reports persist.
set -euo pipefail
# shellcheck source=scripts/_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"

rebuild=0
if [ "${1:-}" = "--rebuild" ]; then rebuild=1; shift; fi
case "${1:-}" in -h|--help) usage "${BASH_SOURCE[0]}"; exit 0 ;; esac

command -v docker >/dev/null 2>&1 || fail "docker is not installed"
cd "$ROOT"
image="alphaaudit:local"

if [ "$rebuild" -eq 1 ] || ! docker image inspect "$image" >/dev/null 2>&1; then
  say "building $image"
  docker build -f infrastructure/Dockerfile -t "$image" .
fi

mkdir -p data/raw results
exec docker run --rm \
  --user "$(id -u):$(id -g)" \
  -v "$ROOT/data:/app/data" \
  -v "$ROOT/results:/app/results" \
  "$image" "$@"
