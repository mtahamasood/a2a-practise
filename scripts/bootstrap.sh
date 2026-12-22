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
  4. build the TCK's environment (.tck-venv, Python 3.12) from tools/tck-requirements.txt
  5. install the pre-push hook that runs G6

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
  [ "$head" = "$pin" ] && continue
  fix="git submodule update --init"
  # That command follows the index, so a staged move has to be unstaged first.
  [ "$(git rev-parse --verify --quiet ":$path")" = "$pin" ] || fix="git restore --staged $path && $fix"
  die "$path is at ${head:0:12}, pinned at ${pin:0:12}; run: $fix"
done

uv sync --locked || die "uv sync --locked failed for the lab"

# Absolute paths: uv resolves a relative environment path inside a project.
# --clear lets bootstrap be run again.
uv venv --clear --python 3.12 "$ROOT/.tck-venv" || die "creating .tck-venv failed"
# Not the TCK's own lock: its hashes would build some packages from source on 3.12 (R20).
uv pip install --python "$ROOT/.tck-venv" --require-hashes -r "$ROOT/tools/tck-requirements.txt" ||
  die "installing tools/tck-requirements.txt into .tck-venv failed"

bash "$ROOT/scripts/install-pre-push.sh" || die "installing the pre-push hook failed"

echo 'bootstrap: done; next, see "Start the reference agent" in README.md'
