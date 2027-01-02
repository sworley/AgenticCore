#!/usr/bin/env bash
# upgrade-check.sh - Decide whether an adopted tree can be upgraded in place,
# or must be re-exported (ADR-0015) with the project plane carried over.
#
# An adopter tree is SEVERED (clean git init, no framework history), so a git
# merge/rebase against the framework is impossible. This tool answers: "is the
# forward delta from my recorded baseline to the target ref a clean, low-risk
# change I can adopt, or must I re-export a fresh harness and carry projects/ over?"
#
# It implements the upgrade decision model (hard stop = re-export):
#   A. Baseline resolvable - source_commit in framework-version.txt resolves in
#                            the framework repo. Else RE-ADOPT.
#   B. Ancestry (STRICT)    - merge-base(baseline,target) == baseline (clean
#                            forward lineage). Else RE-EXPORT (hard stop).
#   C. Zero conflicts       - no file the adopter customized was ALSO changed
#                            upstream (blob compare adopter copy vs baseline).
#                            Else RECONCILE.
#   D. Posture-preserving   - a delta touching guardrail/boundary paths needs a
#                            security-review before adopting (UPGRADE_VALIDATE).
#
# VERSION WARNING: version *numbers* are identifiers only. This gate is ancestry +
# conflict-free + posture-preserving, NOT version distance.
#
# USAGE
#   upgrade-check.sh --src <framework-repo> --dst <adopter-dir> [--against <ref>] [--json]
#
# ARGUMENTS
#   --src <path>   Checkout of the AgenticCore framework repo (has git history)
#   --dst <path>   The adopted/severed adopter tree (must have framework-version.txt)
#   --against <ref>  Framework ref/branch/tag to compare against (default: dev -
#                  the latest integration harness). Pass any branch/tag, e.g. a
#                  release tag for a released upgrade.
#   --json         Emit a machine-readable JSON summary (also sets exit code)
#   -h, --help     Show this help and exit
#
# VERDICT / EXIT CODES
#   UPGRADE           0  clean forward delta, posture preserved - safe to adopt
#   UPGRADE_VALIDATE  0  clean delta that touches guardrails/boundaries; run a
#                        security-review before adopting
#   RECONCILE         1  ancestry shared but the adopter customized a file that
#                        changed upstream - reconcile, or re-export if structural
#   RE-EXPORT         1  ancestry NOT shared (diverged/unrelated) - HARD STOP;
#                        fresh export + carry mddocs/projects/ over
#   RE-ADOPT          2  baseline cannot be determined (missing/unresolvable
#                        source_commit) - re-adopt to capture it first
set -eu

SRC=""
DST=""
AGAINST="dev"
JSON=0

# Guardrail / boundary paths whose change affects security posture. If any delta
# file matches, the upgrade is UPGRADE_VALIDATE (security-review required).
POSTURE_PATTERNS=(
  ".agents/" ".opencode/" "opencode.json" "mcp/" "mddocs/mcp/"
  "PROCESS.md" ".core/invariants.md" ".core/scripts/" "profiles.yaml"
)

usage() {
  cat >&2 << 'EOF'
Usage: upgrade-check.sh --src <framework-repo> --dst <adopter-dir> [--against <ref>] [--json]

Decide whether an adopted tree can be upgraded in place or must be re-exported.

  --src <path>   Checkout of the AgenticCore framework repo (has git history)
  --dst <path>   The adopted/severed adopter tree (must have framework-version.txt)
  --against <ref>  Framework ref/branch/tag to compare against (default: dev)
  --json         Emit a machine-readable JSON summary (also sets exit code)
  -h, --help     Show this help and exit
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --src) SRC="$2"; shift 2 ;;
    --dst) DST="$2"; shift 2 ;;
    --against) AGAINST="$2"; shift 2 ;;
    --json) JSON=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; usage; exit 1 ;;
  esac
done

[ -n "$SRC" ] || { echo "ERROR: --src is required" >&2; usage; exit 1; }
[ -n "$DST" ] || { echo "ERROR: --dst is required" >&2; usage; exit 1; }
[ -d "$SRC/.git" ] || { echo "ERROR: --src is not a git repo: $SRC" >&2; exit 1; }
VERFILE="$DST/framework-version.txt"
[ -f "$VERFILE" ] || { echo "ERROR: $VERFILE not found (is $DST an adopted tree?)" >&2; exit 2; }

# HIL workspace (.00) is a sibling worktree of .01 on branch workspace/owner.
# It is not part of the framework delta, but upgrades must preserve it; the
# hard-stop RE-EXPORT path must not break its link to the old .01 repo.
DST_PARENT="$(cd "$(dirname "$DST")" && pwd -P)"
DST_BASE="$(basename "${DST%/}")"
PROJECT_BASE="$(printf '%s' "$DST_BASE" | sed 's/\.[0-9]*$//')"
HIL_BENCH_DIR="${DST_PARENT}/${PROJECT_BASE}.00"
HIL_BENCH_PRESENT=0
if [ -d "$HIL_BENCH_DIR" ]; then HIL_BENCH_PRESENT=1; fi

git_c() { git -C "$SRC" "$@"; }

# --- A. Baseline ------------------------------------------------------------
BASELINE="$(grep -E '^source_commit:' "$VERFILE" | awk '{print $2}' | tr -d ' \r' || true)"
if [ -z "$BASELINE" ]; then
  REL="$(grep -E '^release:' "$VERFILE" | awk '{print $2}' | tr -d ' \r' || true)"
  BASELINE="$(printf '%s' "$REL" | sed -n 's#.*-g\([0-9a-f][0-9a-f]*\)$#\1#p' || true)"
fi
BASELINE_FULL="$(git_c rev-parse --verify --quiet "${BASELINE}"^{commit} 2>/dev/null || true)"
if [ -z "$BASELINE_FULL" ]; then
  echo "==> RE-ADOPT: baseline '$BASELINE' is missing/unresolvable in $SRC." >&2
  if [ "$JSON" -eq 1 ]; then
    printf '{"verdict":"RE-ADOPT","reason":"baseline_unresolvable","hil_workspace_present":%s}\n' \
      "$([ "$HIL_BENCH_PRESENT" -eq 1 ] && printf true || printf false)"
  else
    echo "    .00 handling: keep the existing .01 + .00 pair intact for rollback; do NOT"
    echo "    delete/move/reattach the old .00. A fresh .01 gets its own .00 only via fresh"
    echo "    adoption or explicit HIL direction; customer repos in the old .00 are not part"
    echo "    of the framework export and require explicit HIL direction to move/retire."
  fi
  exit 2
fi

# --- Target ----------------------------------------------------------------
TARGET="$(git_c rev-parse --verify --quiet "$AGAINST"^{commit} 2>/dev/null || true)"
if [ -z "$TARGET" ]; then
  echo "ERROR: --against ref '$AGAINST' is not resolvable in $SRC." >&2
  exit 2
fi
if [ "$BASELINE_FULL" = "$TARGET" ]; then
  if [ "$JSON" -eq 1 ]; then
    printf '{"verdict":"UPGRADE","behind":0,"hil_workspace_present":%s}\n' \
      "$([ "$HIL_BENCH_PRESENT" -eq 1 ] && printf true || printf false)"
  else
    echo "==> UPGRADE: adopted tree is already at target $AGAINST ($(git_c rev-parse --short "$TARGET"))."
    if [ "$HIL_BENCH_PRESENT" -eq 1 ]; then
      echo "    HIL workspace (.00):   present at $HIL_BENCH_DIR (preserve it; never delete/reprovision)"
    else
      echo "    HIL workspace (.00):   absent (sibling $HIL_BENCH_DIR not found)"
    fi
  fi
  exit 0
fi

# --- B. Ancestry (STRICT) --------------------------------------------------
MB="$(git_c merge-base "$BASELINE_FULL" "$TARGET" 2>/dev/null || true)"
if [ -z "$MB" ]; then
  ANCESTRY="unrelated"
elif [ "$MB" = "$BASELINE_FULL" ]; then
  ANCESTRY="shared_forward"
else
  ANCESTRY="diverged"
fi

# --- Forward delta + conflict detection ------------------------------------
# Changed files between baseline and target (as an array). For each that the
# adopter carries, compare the adopter's copy against the baseline's blob (in
# the framework repo). If they differ, the adopter customized a file that also
# changed upstream -> CONFLICT. Files the adopter left at baseline that changed
# upstream -> SAFE. Files new in the target and absent in the adopter -> ADD.
CHANGED=()
while IFS= read -r p; do
  [ -z "$p" ] && continue
  CHANGED+=("$p")
done < <(git_c diff --name-only --diff-filter=ACMR "$BASELINE_FULL".."$TARGET" 2>/dev/null || true)

CONFLICT_FILES=()
SAFE_FILES=()
ADD_FILES=()
for p in "${CHANGED[@]}"; do
  if [ -e "$DST/$p" ]; then
    # Adopter carries this file.
    if git_c cat-file -e "${BASELINE_FULL}:$p" 2>/dev/null; then
      # Existed in baseline. Did the adopter change it from the baseline copy?
      base_blob="$(git_c show "${BASELINE_FULL}:$p" 2>/dev/null || true)"
      adv_blob="$(cat "$DST/$p" 2>/dev/null || true)"
      if [ "$base_blob" != "$adv_blob" ]; then
        CONFLICT_FILES+=("$p")
      else
        SAFE_FILES+=("$p")
      fi
    else
      # Did not exist in baseline, but the adopter has it: the adopter introduced
      # it independently while upstream also added it -> reconcile.
      CONFLICT_FILES+=("$p")
    fi
  else
    # Not present in the adopter tree: a new/added file (adopt if it ships), or a
    # framework-internal file the adopter never carried.
    if git_c cat-file -e "${BASELINE_FULL}:$p" 2>/dev/null; then
      # Existed in baseline but absent in adopter: either the adopter deleted it,
      # or it's a framework-internal file that was never exported. Not a conflict.
      :
    else
      ADD_FILES+=("$p")
    fi
  fi
done

# --- D. Posture (guardrail/boundary) changes -------------------------------
POSTURE=()
for p in "${CHANGED[@]}"; do
  for pat in "${POSTURE_PATTERNS[@]}"; do
    case "$p" in
      "$pat"*) POSTURE+=("$p"); break ;;
    esac
  done
done

# --- E. ADR namespace / governance-plane discipline ------------------------
# Framework ADRs are `AC ADR-NNNN` in the management plane
# (mddocs/management/governance/decisions/). Adopter project ADRs are
# `<PROJECT> ADR-NNNN` in the project plane (mddocs/projects/<context>/decisions/)
# with an independent number space. Drafting bare `ADR-NNNN` in the management
# plane, or editing the framework's governance indices, collides on upgrade.
NAMESPACE_ISSUES=()
# Framework decision files at baseline OR target (a framework ADR the tree
# already carries or will receive is NOT an adopter leak).
FW_DECISIONS="$( { git_c ls-tree -r --name-only "$BASELINE_FULL" -- mddocs/management/governance/decisions/ 2>/dev/null; \
                   git_c ls-tree -r --name-only "$TARGET" -- mddocs/management/governance/decisions/ 2>/dev/null; } | sort -u )"
DECISIONS_DIR="$DST/mddocs/management/governance/decisions"
if [ -d "$DECISIONS_DIR" ]; then
  for f in "$DECISIONS_DIR"/*.md; do
    [ -e "$f" ] || continue
    rel="${f#"$DST"/}"
    if ! printf '%s\n' "$FW_DECISIONS" | grep -qxF "$rel"; then
      NAMESPACE_ISSUES+=("$rel (adopter ADR in framework management plane)")
    fi
  done
fi
for g in mddocs/management/governance/decisions/index.md \
         mddocs/SUMMARY.md \
         mddocs/management/governance/decisions/supersession-ledger.yaml; do
  [ -e "$DST/$g" ] || continue
  if git_c cat-file -e "${BASELINE_FULL}:$g" 2>/dev/null; then
    if [ "$(git_c show "${BASELINE_FULL}:$g" 2>/dev/null || true)" != "$(cat "$DST/$g" 2>/dev/null || true)" ]; then
      NAMESPACE_ISSUES+=("$g (framework governance index modified by adopter)")
    fi
  fi
done

# --- Verdict ---------------------------------------------------------------
BEHIND="$(git_c rev-list --count "$BASELINE_FULL".."$TARGET" 2>/dev/null || echo 0)"
if [ "$ANCESTRY" != "shared_forward" ]; then
  DELTA_EXISTS=0
fi
if [ "$ANCESTRY" != "shared_forward" ]; then
  VERDICT="RE-EXPORT"
elif [ "${#CONFLICT_FILES[@]}" -gt 0 ] || [ "${#NAMESPACE_ISSUES[@]}" -gt 0 ]; then
  VERDICT="RECONCILE"
elif [ "${#POSTURE[@]}" -gt 0 ]; then
  VERDICT="UPGRADE_VALIDATE"
else
  VERDICT="UPGRADE"
fi

# json_arr - print an array as a JSON array literal ([...] or []).
json_arr() {
  local -n _a="$1"
  if [ "${#_a[@]}" -eq 0 ]; then
    printf '[]'
  else
    printf '[%s]' "$(printf '"%s",' "${_a[@]}" | sed 's/,$//')"
  fi
}

emit_json() {
  printf '{\n'
  printf '  "verdict": "%s",\n' "$VERDICT"
  printf '  "ancestry": "%s",\n' "$ANCESTRY"
  printf '  "baseline": "%s",\n' "$BASELINE_FULL"
  printf '  "target": "%s",\n' "$TARGET"
  printf '  "against": "%s",\n' "$AGAINST"
  printf '  "behind": %s,\n' "$BEHIND"
  printf '  "conflicts": %s,\n' "$(json_arr CONFLICT_FILES)"
  printf '  "safe_updates": %s,\n' "$(json_arr SAFE_FILES)"
  printf '  "to_add": %s,\n' "$(json_arr ADD_FILES)"
  printf '  "namespace_issues": %s,\n' "$(json_arr NAMESPACE_ISSUES)"
  printf '  "posture_changes": %s,\n' "$(json_arr POSTURE)"
  printf '  "hil_workspace_present": %s\n' "$([ "$HIL_BENCH_PRESENT" -eq 1 ] && printf true || printf false)"
  printf '}\n'
}

if [ "$JSON" -eq 1 ]; then
  emit_json
  case "$VERDICT" in
    UPGRADE|UPGRADE_VALIDATE) exit 0 ;;
    RECONCILE|RE-EXPORT) exit 1 ;;
    *) exit 2 ;;
  esac
fi

TARGET_SHORT="$(git_c rev-parse --short "$TARGET")"
echo "==> AgenticCore upgrade check (against $AGAINST)"
echo "    baseline (last adopt): $(git_c rev-parse --short "$BASELINE_FULL")"
echo "    target (framework):    $AGAINST ($TARGET_SHORT)"
echo "    commits behind:        $BEHIND"
echo "    ancestry:              $ANCESTRY"
echo "    conflicts:             ${#CONFLICT_FILES[@]} file(s) the adopter customized that also changed upstream"
echo "    safe updates:          ${#SAFE_FILES[@]} file(s) the adopter left at baseline"
echo "    to add:                ${#ADD_FILES[@]} file(s) new in the target"
echo "    namespace issues:      ${#NAMESPACE_ISSUES[@]} (adopter ADR in the framework management plane, or a modified framework index)"
if [ "$HIL_BENCH_PRESENT" -eq 1 ]; then
  echo "    HIL workspace (.00):   present at $HIL_BENCH_DIR"
else
  echo "    HIL workspace (.00):   absent (sibling $HIL_BENCH_DIR not found)"
fi
echo ""
if [ "${#CONFLICT_FILES[@]}" -gt 0 ]; then
  echo "  conflict files:"
  printf '    %s\n' "${CONFLICT_FILES[@]}"
fi
if [ "${#NAMESPACE_ISSUES[@]}" -gt 0 ]; then
  echo "  ADR namespace / plane issues:"
  printf '    %s\n' "${NAMESPACE_ISSUES[@]}"
fi
echo ""
case "$VERDICT" in
  UPGRADE)
    echo "==> $VERDICT - clean forward delta, posture preserved. Adopt by overlaying the"
    echo "    framework-managed changed files from a fresh target export, preserving the"
    echo "    adopter's project plane (mddocs/projects/). Then re-run the adapter + validate."
    echo "    .00 HIL workspace: preserve the existing worktree/customer repos (never delete"
    echo "    or reprovision); if canonical Pattern H overlay inputs changed, refresh .00"
    echo "    AGENT.md/opencode.json in place."
    exit 0
    ;;
  UPGRADE_VALIDATE)
    echo "==> $VERDICT - clean forward delta, but it touches guardrail/boundary paths. Run a"
    echo "    security-review before adopting (posture must not degrade):"
    printf '    %s\n' "${POSTURE[@]}"
    echo "    Then overlay + re-run the adapter + validate."
    echo "    .00 HIL workspace: preserve the existing worktree/customer repos (never delete"
    echo "    or reprovision); if canonical Pattern H overlay inputs changed, refresh .00"
    echo "    AGENT.md/opencode.json in place."
    exit 0
    ;;
  RECONCILE)
    echo "==> $VERDICT - ancestry shared, but the adopter customized file(s) that changed"
    echo "    upstream, and/or has ADR/namespace issues in the framework management plane."
    echo ""
    echo "    ADR discipline: framework ADRs are AC ADR-NNNN in"
    echo "      mddocs/management/governance/decisions/. Adopter project ADRs are"
    echo "      <PROJECT> ADR-NNNN in the PROJECT plane (mddocs/projects/<context>/decisions/),"
    echo "      with an independent number space. Move any bare ADR-NNNN files out of the"
    echo "      management plane and re-append adopter rows after adopting the framework indices."
    echo "    Reconcile, or re-export a fresh harness + carry mddocs/projects/ over."
    echo "    Preserve .00 (existing HIL worktree/customer repos); never delete or reprovision"
    echo "    it. If re-export is chosen, follow the hard-stop .00 guidance below."
    exit 1
    ;;
  RE-EXPORT)
    echo "==> $VERDICT - ancestry NOT shared ($ANCESTRY). HARD STOP: do not attempt an in-place"
    echo "    upgrade. Re-export a fresh harness (export-framework.sh --flow empty) and carry"
    echo "    the project plane (mddocs/projects/) over into the new tree."
    echo "    .00 handling: keep the existing .01 + .00 pair intact for rollback; do NOT delete,"
    echo "    move, reattach, or point the old .00 worktree at a new repository. A fresh export/"
    echo "    .01 gets its own .00 only via fresh adoption or explicit HIL direction"
    echo "    (provision-bench.sh --pattern h after repo/initial commit). Customer repos/content"
    echo "    in the old .00 are not part of the framework export - HIL decides and directs any"
    echo "    copy/retirement; never copy customer repos into the new .00 automatically."
    exit 1
    ;;
  *)
    echo "==> $VERDICT" ; exit 2 ;;
esac
