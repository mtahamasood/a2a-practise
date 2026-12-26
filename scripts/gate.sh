#!/usr/bin/env bash
# Phase 0 D4, phase 1 D11 and D12. Runs G1-G9 in order and stops at the first gate that fails, naming it.
set -euo pipefail

usage() {
  cat <<'USAGE'
usage: scripts/gate.sh [--list | -h]

Run every gate; scripts/bootstrap.sh must have run. --list prints the gates and the
test modules in each, and runs nothing.
USAGE
}

cd "$(dirname "${BASH_SOURCE[0]}")/.."
# Nothing is written inside vendor/, not even a __pycache__.
export PYTHONDONTWRITEBYTECODE=1
python=.venv/bin/python

# The tests that run the real reference agent; every other test module is a unit test.
e2e=(tests.test_e2e tests.test_executor tests.test_labagent tests.test_schema_e2e tests.test_tap_e2e)
unit=()
for file in tests/test_*.py; do
  module="tests.$(basename "$file" .py)"
  [[ " ${e2e[*]} " == *" $module "* ]] || unit+=("$module")
done

gates=(G1 G2 G3 G4 G5 G6 G7 G8 G9)
declare -A title=(
  [G1]="lint" [G2]="types" [G3]="unit tests" [G4]="end-to-end tests"
  [G5]="TCK conformance" [G6]="no run output tracked" [G7]="named checks exist"
  [G8]="citations resolve" [G9]="lesson blocks run as written"
)

# What G7 printed. Its last line counts the checks an open phase still owes, if any.
claims=""

run() {
  case "$1" in
    G1) .venv/bin/ruff check . ;;
    G2) "$python" -m mypy ;;
    G3) "$python" -m unittest "${unit[@]}" ;;
    G4) "$python" -m unittest "${e2e[@]}" ;;
    G5) "$python" -m tools.g5 ;;
    G6) "$python" -m tools.no_run_output ;;
    G7)
      claims="$("$python" -m tools.check_claims)" || {
        echo "$claims"
        return 1
      }
      [ -z "$claims" ] || echo "$claims"
      ;;
    G8) "$python" -m tools.citations ;;
    G9) "$python" -m tools.lessons ;;
  esac
}

case "${1-}" in
  "") ;;
  --list)
    for gate in "${gates[@]}"; do
      echo "$gate ${title[$gate]}"
      case "$gate" in
        G3) printf '  %s\n' "${unit[@]}" ;;
        G4) printf '  %s\n' "${e2e[@]}" ;;
      esac
    done
    exit 0
    ;;
  -h | --help)
    usage
    exit 0
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac

if [ ! -x "$python" ]; then
  echo "gate: no .venv; run scripts/bootstrap.sh" >&2
  exit 1
fi

for gate in "${gates[@]}"; do
  echo "== $gate ${title[$gate]}"
  run "$gate" || {
    echo "gate: $gate (${title[$gate]}) failed" >&2
    exit 1
  }
done
pending="${claims##*$'\n'}"
echo "gate: all passed${pending:+; $pending}"
