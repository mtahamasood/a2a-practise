#!/usr/bin/env bash
# Phase 0 D7: installs a pre-push hook that runs G6 over the commits being pushed.
set -euo pipefail

marker="# a2a-practise G6"
cd "$(dirname "${BASH_SOURCE[0]}")/.."
hooks="$(git rev-parse --git-path hooks)"
hook="$hooks/pre-push"

if [ -e "$hook" ] && ! grep -qF "$marker" "$hook"; then
  printf 'install-pre-push: %s exists and is not ours; not replacing it\n' "$hook" >&2
  exit 1
fi
mkdir -p "$hooks"
cat >"$hook" <<HOOK
#!/usr/bin/env bash
$marker
exec python3 -I "\$(git rev-parse --show-toplevel)/tools/no_run_output.py" --pre-push "\$1"
HOOK
chmod +x "$hook"
