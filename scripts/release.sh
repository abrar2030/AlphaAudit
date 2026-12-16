#!/usr/bin/env bash
# Check a release and create its git tag. Nothing is pushed.
#
# Usage: bash scripts/release.sh VERSION [--dry-run]
#
#   VERSION    the version to release, for example 1.0.1 (without the v)
#   --dry-run  run every check but do not create the tag
#
# Requires a clean working tree, a version that matches pyproject.toml and
# alphaaudit.__version__, and a passing scripts/check.sh --build. Pushing the
# tag starts the release workflow.
set -euo pipefail
# shellcheck source=scripts/_common.sh
. "$(dirname "${BASH_SOURCE[0]}")/_common.sh"

version=""
dry=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) dry=1 ;;
    -h|--help) usage "${BASH_SOURCE[0]}"; exit 0 ;;
    -*) fail "unknown option $1" ;;
    *) version="$1" ;;
  esac
  shift
done
[ -n "$version" ] || fail "give the version to release, for example 1.0.1"

cd "$ROOT"
need git
git rev-parse --git-dir >/dev/null 2>&1 || fail "not a git repository"
git var GIT_COMMITTER_IDENT >/dev/null 2>&1 || fail "git has no name and email. Set user.name and user.email first."
[ -z "$(git status --porcelain)" ] || fail "the working tree has uncommitted changes"
git rev-parse -q --verify "refs/tags/v$version" >/dev/null && fail "tag v$version already exists"

declared="$(python3 - <<'PY'
import tomllib
print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])
PY
)"
[ "$declared" = "$version" ] || fail "pyproject.toml says $declared, not $version"
grep -q "__version__ = \"$version\"" code/alphaaudit/__init__.py \
  || fail "code/alphaaudit/__init__.py does not say $version"

bash "$ROOT/scripts/check.sh" --build

if [ "$dry" -eq 1 ]; then
  say "dry run complete, v$version would be tagged"
else
  git tag -a "v$version" -m "AlphaAudit $version"
  say "tagged v$version"
  echo "Publish with: git push origin v$version"
fi
