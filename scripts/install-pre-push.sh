#!/usr/bin/env bash
# Phase 0 D7: installs a pre-push hook that runs G6 over the commits being pushed.
set -euo pipefail

marker="# a2a-practise G6"
cd "$(dirname "${BASH_SOURCE[0]}")/.."
hooks="$(git rev-parse --git-path hooks)"
hook="$hooks/pre-push"

# core.hooksPath may put the hooks where other repositories run them too.
common="$(realpath -m "$(git rev-parse --git-common-dir)")"
if [[ "$(realpath -m "$hooks")/" != "$common"/* ]]; then
  echo "install-pre-push: core.hooksPath puts hooks outside this repository; no hook installed (CI runs G6)" >&2
  exit 0
fi

if [ -e "$hook" ] && ! grep -qF "$marker" "$hook"; then
  printf 'install-pre-push: %s exists and is not ours; not replacing it\n' "$hook" >&2
  exit 1
fi
mkdir -p "$hooks"
cat >"$hook" <<HOOK
#!/usr/bin/env bash
$marker
tool="\$(git rev-parse --show-toplevel)/tools/no_run_output.py"
if [ ! -f "\$tool" ]; then
  echo "pre-push: this checkout has no tools/no_run_output.py, so G6 cannot run; git push --no-verify skips it" >&2
  exit 1
fi
exec python3 -I "\$tool" --pre-push "\$1"
HOOK
chmod +x "$hook"
