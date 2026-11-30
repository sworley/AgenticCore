#!/usr/bin/env bash
# framework-gap.sh - Report the delta between an adopted tree and the framework.
#
# An adopter repo is SEVERED (clean git init, no framework history - ADR-0015
# D-1), so git diff/apply across the two trees does not work. Instead, the export
# records the framework SOURCE COMMIT in framework-version.txt (see
# export-framework.sh). This tool reads that recorded "where it last ran from"
# baseline and reports the gap to the framework checkout's current HEAD:
#   - the commit range between them
#   - the files that changed in that range
#   - a one-line verdict (up to date, or N commit(s) behind)
#
# This makes a pull + re-adopt DH-AWARE: you can see exactly what changed since
# the last adopt before re-exporting, and reconcile only the affected files.
#
# USAGE
#   framework-gap.sh --src <framework-repo> --dst <adopter-dir> [--against <ref>] [--raw] [--json]
#
# ARGUMENTS
#   --src <path>  Checkout of the AgenticCore framework repo (has git history)
#   --dst <path>  The adopted/severed adopter tree (must have framework-version.txt)
#   --against <ref>  Framework ref to compare against (default: main - the
#                 properly-adopted/released baseline). Pass a branch (e.g.
#                 feat/provider-agnostic-model-profiles) or a tag for branch
#                 development/testing.
#   --raw         Only print the commit range + changed-file lines (no table)
#   --json        Emit a machine-readable JSON summary
#   -h, --help    Show this help and exit
#
# EXIT CODES
#   0  Always (informational); --json sets exit 1 if the adopter is behind.
set -eu

SRC=""
DST=""
AGAINST="main"
RAW=0
JSON=0

usage() {
  cat >&2 << 'EOF'
Usage: framework-gap.sh --src <framework-repo> --dst <adopter-dir> [--against <ref>] [--raw] [--json]

Report the delta between an adopted tree and a framework ref.

  --src <path>  Checkout of the AgenticCore framework repo (has git history)
  --dst <path>  The adopted/severed adopter tree (must have framework-version.txt)
  --against <ref>  Framework ref to compare against (default: main). Pass a
                branch/tag for branch development/testing.
  --raw         Print only the commit range + changed-file lines
  --json        Emit a machine-readable JSON summary
  -h, --help    Show this help and exit
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --src) SRC="$2"; shift 2 ;;
    --dst) DST="$2"; shift 2 ;;
    --against) AGAINST="$2"; shift 2 ;;
    --raw) RAW=1; shift ;;
    --json) JSON=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; usage; exit 1 ;;
  esac
done

[ -n "$SRC" ] || { echo "ERROR: --src is required" >&2; usage; exit 1; }
[ -n "$DST" ] || { echo "ERROR: --dst is required" >&2; usage; exit 1; }
[ -d "$SRC/.git" ] || { echo "ERROR: --src is not a git repo: $SRC" >&2; exit 1; }
VERFILE="$DST/framework-version.txt"
[ -f "$VERFILE" ] || { echo "ERROR: $VERFILE not found (is $DST an adopted tree?)" >&2; exit 1; }

# Resolve the recorded baseline commit.
BASELINE="$(grep -E '^source_commit:' "$VERFILE" | awk '{print $2}' | tr -d ' \r' || true)"
if [ -z "$BASELINE" ]; then
  # Older adopt: fall back to the git-describe short SHA in `release: ...-g<sha>`.
  REL="$(grep -E '^release:' "$VERFILE" | awk '{print $2}' | tr -d ' \r' || true)"
  BASELINE="$(printf '%s' "$REL" | sed -n 's#.*-g\([0-9a-f][0-9a-f]*\)$#\1#p' || true)"
fi

# Resolve the framework ref to compare against (default: main - the released /
# properly-adopted baseline). Overridable for branch development/testing.
TARGET="$(git -C "$SRC" rev-parse --verify "$AGAINST"^{commit} 2>/dev/null || echo '')"
if [ -z "$TARGET" ]; then
  echo "ERROR: --against ref '$AGAINST' is not a resolvable commit in $SRC." >&2
  exit 1
fi

if [ -z "$BASELINE" ]; then
  echo "ERROR: no baseline commit recorded (source_commit missing); re-adopt to capture it." >&2
  exit 1
fi

BASELINE_FULL="$(git -C "$SRC" rev-parse --verify "$BASELINE"^{commit} 2>/dev/null || echo '')"
TARGET_SHORT="$(git -C "$SRC" rev-parse --short "$TARGET" 2>/dev/null || echo "$TARGET")"
BASELINE_SHORT="$(git -C "$SRC" rev-parse --short "$BASELINE_FULL" 2>/dev/null || echo "$BASELINE")"

if [ -z "$BASELINE_FULL" ]; then
  echo "ERROR: baseline '$BASELINE' is not a resolvable commit in $SRC; re-adopt to capture a valid source_commit." >&2
  exit 1
fi

if [ "$BASELINE_FULL" = "$TARGET" ]; then
  BEHIND=0
else
  BEHIND=$(git -C "$SRC" rev-list --count "$BASELINE_FULL".."$TARGET" 2>/dev/null || echo 0)
fi

if [ "$JSON" -eq 1 ]; then
  {
    printf '{\n'
    printf '  "against": "%s",\n' "$AGAINST"
    printf '  "baseline": "%s",\n' "$BASELINE_FULL"
    printf '  "target": "%s",\n' "$TARGET"
    printf '  "behind": %s,\n' "$BEHIND"
    printf '  "up_to_date": %s\n' "$([ "$BEHIND" -eq 0 ] && echo true || echo false)"
    printf '}\n'
  }
  [ "$BEHIND" -gt 0 ] && exit 1 || exit 0
fi

if [ "$BEHIND" -eq 0 ]; then
  echo "==> up to date: adopted tree matches framework $AGAINST ($TARGET_SHORT)"
  exit 0
fi

echo "==> AgenticCore adopter gap (against $AGAINST)"
echo "    baseline (last adopt):  $BASELINE_SHORT"
echo "    framework target:       $AGAINST ($TARGET_SHORT)"
echo "    commits behind:         $BEHIND"

if [ "$RAW" -eq 1 ]; then
  echo "-- commit range ($BASELINE_SHORT..$TARGET_SHORT) --"
  git -C "$SRC" log --oneline "$BASELINE_FULL".."$TARGET" 2>/dev/null || true
  echo "-- changed files --"
  git -C "$SRC" diff --name-status "$BASELINE_FULL".."$TARGET" 2>/dev/null || true
else
  echo
  echo "-- commit range ($BASELINE_SHORT..$TARGET_SHORT) --"
  git -C "$SRC" log --oneline "$BASELINE_FULL".."$TARGET" 2>/dev/null || true
  echo
  echo "-- changed files --"
  git -C "$SRC" diff --name-status "$BASELINE_FULL".."$TARGET" 2>/dev/null || true
  echo
  echo "==> To update, pull the framework checkout and RE-ADOPT (see adopter-upgrade.md / the Agent-Ops adopter runbook). Keep the adopter's customizations; reconcile the files above."
fi
exit 0
