#!/bin/sh
# check-opencode-snapshots.sh - Fail if any OpenCode config in the repo enables
# filesystem snapshots.
#
# OpenCode's `snapshots` (undo/revert filesystem capture) is ENABLED BY DEFAULT and
# writes the complete contents of tracked + eligible untracked files into a
# separate internal object database under the OpenCode data directory (sensitive
# local data; runaway accumulation risk). The harness therefore requires explicit
# `"snapshots": false` in every OpenCode config it ships. Absence is treated as
# enabled (the OpenCode default), so it also fails.
#
# Usage:
#   ./mddocs/scripts/check-opencode-snapshots.sh
#
# Exit codes:
#   0  All OpenCode configs explicitly disable snapshots
#   1  One or more configs enable snapshots (explicitly or by omission)

set -u

found=0
tmp_out="$(mktemp)"
git ls-files | while IFS= read -r f; do
  case "$f" in
    opencode.json|opencode.jsonc|opencode.json.template|*/opencode.json|*/opencode.jsonc|*/opencode.json.template) ;;
    *) continue ;;
  esac
  [ -f "$f" ] || continue
  # JSONC-tolerant: drop comment-only lines, then read the snapshots key-value.
  val="$(grep -vE '^[[:space:]]*(//|/\*|\*)' "$f" | grep -iE '"snapshots"[[:space:]]*:' | head -1)"
  if [ -z "$val" ]; then
    echo "check-opencode-snapshots: $f - 'snapshots' not set (OpenCode defaults to ENABLED); add \"snapshots\": false" >> "$tmp_out"
  elif ! printf '%s\n' "$val" | grep -qiE '"snapshots"[[:space:]]*:[[:space:]]*false'; then
    echo "check-opencode-snapshots: $f - 'snapshots' is not disabled: $val" >> "$tmp_out"
  fi
done
if [ -s "$tmp_out" ]; then
  cat "$tmp_out"
  found=1
fi
rm -f "$tmp_out"

if [ "$found" -eq 0 ]; then
  echo "check-opencode-snapshots: all OpenCode configs disable snapshots"
else
  echo "check-opencode-snapshots: FAIL - an OpenCode config enables snapshots"
fi
exit "$found"
