#!/usr/bin/env bash
# Phase 0 D3. Stops at the first failure with a one-line reason.
set -euo pipefail

usage() {
  cat <<'USAGE'
usage: scripts/bootstrap.sh [-h]

Prepare the lab from a `git clone --recurse-submodules`:
  1. check that uv is installed
  2. check that both submodules are at their pinned commits
  3. sync the lab's environment (.venv) from uv.lock
  4. build the TCK's environment (.tck-venv, Python 3.12) from the TCK's lock

It checks out nothing itself. It is the only step that uses the network.
USAGE
}

die() {
  printf 'bootstrap: %s\n' "$1" >&2
  exit 1
}

case "${1-}" in
  "") ;;
  -h | --help)
    usage
    exit 0
    ;;
  *) die "unknown argument: $1 (see -h)" ;;
esac

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

command -v uv >/dev/null || die "uv is not installed: https://docs.astral.sh/uv/"

for path in vendor/spec vendor/tck; do
  pin="$(git rev-parse --verify --quiet "HEAD:$path")" ||
    die "no pinned commit for $path: this is not a git clone of the lab"
  # Without its own .git, git would answer for the lab's repository instead.
  [ -e "$path/.git" ] || die "$path is missing; run: git submodule update --init"
  head="$(git -C "$path" rev-parse HEAD)" || die "cannot read the commit of $path"
  [ "$head" = "$pin" ] ||
    die "$path is at ${head:0:12}, pinned at ${pin:0:12}; run: git submodule update --init"
done

uv sync --locked || die "uv sync --locked failed for the lab"

requirements="$(mktemp)"
trap 'rm -f "$requirements"' EXIT
# Absolute paths: uv resolves a relative environment path inside the project, the submodule.
uv export --locked --no-dev --no-emit-project --project "$ROOT/vendor/tck" \
  --output-file "$requirements" >/dev/null || die "exporting the TCK's lock failed"
uv venv --python 3.12 "$ROOT/.tck-venv" || die "creating .tck-venv failed"
uv pip install --python "$ROOT/.tck-venv" -r "$requirements" ||
  die "installing the TCK's requirements into .tck-venv failed"
