#!/usr/bin/env bash
# test-adopt-target-handling.sh - Regression test harness for TC-084 and TC-085.
#
# TC-084: adopt.sh Steps 6-7 fail with a relative --target (double-nested
#   path bug). Proves that adopt.sh end-to-end with a RELATIVE --target
#   (e.g. ./my-project.01) correctly canonicalizes to an absolute path before
#   Steps 6-7 run - no "No such file or directory" false failures.
#
# TC-085: adopt.sh / export-framework.sh have no decision point for --target.
#   Proves:
#   (a) --target omitted + interactive TTY prompt (simulated via expect or
#       here-string input)
#   (b) --target omitted + non-interactive fails clearly (stdin not a TTY)
#   (c) --target supplied + confirmation step surfaces it back before mkdir -p
#       (confirmed via --yes skip path and the aborting path)
#
# All throwaway target dirs are created under $TMPDIR (never inside the repo).
# Cleaned up on exit via trap.
#
# Usage:
#   test-adopt-target-handling.sh [--workdir <dir>] [--keep] [--skip-e2e]
#
# Arguments:
#   --workdir <dir>  Directory to create test repos under (default: mktemp -d)
#   --keep           Do not delete the workdir on exit (for manual inspection)
#   --skip-e2e       Skip the full end-to-end adopt.sh tests (Groups 1-2) that
#                    invoke export-framework.sh and do a real export; useful if
#                    you only want to test the arg-parse / confirm behavior.
#
# Exit codes:
#   0  All test cases passed
#   1  One or more test cases failed - see per-case FAIL lines
#
# See mddocs/scripts/test-export-framework-severance.sh for the sibling test
# harness this one's style and conventions follow.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRAMEWORK_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ADOPT_SCRIPT="$SCRIPT_DIR/setup/adopt.sh"
EXPORT_SCRIPT="$SCRIPT_DIR/export-framework.sh"

WORKDIR=""
KEEP=0
SKIP_E2E=0

while [ $# -gt 0 ]; do
  case "$1" in
    --workdir) WORKDIR="$2"; shift 2 ;;
    --keep)    KEEP=1; shift ;;
    --skip-e2e) SKIP_E2E=1; shift ;;
    -h|--help)
      printf 'Usage: %s [--workdir <dir>] [--keep] [--skip-e2e]\n' "$0"
      exit 0
      ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

if [ -z "$WORKDIR" ]; then
  WORKDIR="$(mktemp -d "${TMPDIR:-/tmp}/adopt-target-test.XXXXXX")"
else
  mkdir -p "$WORKDIR"
  WORKDIR="$(cd "$WORKDIR" && pwd)"
fi

if [ "$KEEP" -eq 0 ]; then
  trap 'rm -rf "$WORKDIR"' EXIT
fi

PASS=0
FAIL=0
FAILED_CASES=()

pass_case() {
  printf 'PASS: %s\n' "$1"
  PASS=$((PASS + 1))
}

fail_case() {
  printf 'FAIL: %s\n' "$1"
  FAIL=$((FAIL + 1))
  FAILED_CASES+=("$1")
}

echo "=================================================================="
echo "adopt.sh / export-framework.sh target-handling test harness (TC-084, TC-085)"
echo "  framework root: $FRAMEWORK_ROOT"
echo "  adopt script:   $ADOPT_SCRIPT"
echo "  export script:  $EXPORT_SCRIPT"
echo "  workdir:        $WORKDIR"
echo "=================================================================="
echo ""

# ---------------------------------------------------------------------------
# Group 1 - TC-084: adopt.sh end-to-end with a RELATIVE --target (the
# regression that shipped as the TC-079/v1.6.0 defect).
#
# We run adopt.sh from a sub-directory of $WORKDIR and pass a RELATIVE
# --target path (./my-project - the exact README form; adopt.sh appends .01).
# Steps 6-7 must run and report real status, not "No such file or directory".
#
# --tool none (the adopt.sh default) skips generating a runtime adapter, so
# we don't need a live AI toolchain/codex install for this e2e.
#
# --yes skips the TC-085 confirmation prompt (we test that separately).
# ---------------------------------------------------------------------------
if [ "$SKIP_E2E" -eq 0 ]; then
  echo "-- Group 1: TC-084 - adopt.sh with RELATIVE --target (regression) --"

  # Create a parent workdir that ADOPT.SH will cd INTO implicitly, then pass
  # a relative path from there.
  G1_PARENT="$WORKDIR/g1_parent"
  mkdir -p "$G1_PARENT"
  G1_RELATIVE_TARGET="./my-project"
  G1_ABS_TARGET="$G1_PARENT/my-project.01"

  # Run from inside G1_PARENT so the relative path is valid
  ( cd "$G1_PARENT" && bash "$ADOPT_SCRIPT" \
      --target "$G1_RELATIVE_TARGET" \
      --slug TEST \
      --tool none \
      --yes \
    ) > "$WORKDIR/g1_adopt.out" 2>&1 || true

  # TC-084 core assertion: no "No such file or directory" for check-env.sh
  # or opencode.json paths. The export itself may report warnings
  # (missing env vars, missing mdbook) but the path errors must be gone.
  if grep -q 'No such file or directory' "$WORKDIR/g1_adopt.out" 2>/dev/null; then
    fail_case "TC-084 (Group1): RELATIVE --target: no 'No such file or directory' from Steps 6-7 (TC-084 regression)"
    sed 's/^/  /' "$WORKDIR/g1_adopt.out"
  else
    pass_case "TC-084 (Group1): RELATIVE --target: no 'No such file or directory' from Steps 6-7"
  fi

  # The target directory must have been created at the ABSOLUTE resolved path
  if [ -d "$G1_ABS_TARGET" ]; then
    pass_case "TC-084 (Group1): RELATIVE --target: target directory created at correct absolute path"
  else
    fail_case "TC-084 (Group1): RELATIVE --target: target directory created at correct absolute path (not found: $G1_ABS_TARGET)"
    sed 's/^/  /' "$WORKDIR/g1_adopt.out"
  fi

  # framework-version.txt must exist (export ran correctly)
  if [ -f "$G1_ABS_TARGET/framework-version.txt" ]; then
    pass_case "TC-084 (Group1): RELATIVE --target: framework-version.txt present (export succeeded)"
  else
    fail_case "TC-084 (Group1): RELATIVE --target: framework-version.txt present (export succeeded)"
    sed 's/^/  /' "$WORKDIR/g1_adopt.out"
  fi

  # The output must show Step 6 ran (check-env.sh path line, not "skipping")
  # but not produce the double-nested path error
  if grep -q 'Step 6' "$WORKDIR/g1_adopt.out" 2>/dev/null; then
    pass_case "TC-084 (Group1): RELATIVE --target: Step 6 ran (check-env output present)"
  else
    fail_case "TC-084 (Group1): RELATIVE --target: Step 6 ran (check-env output present)"
    sed 's/^/  /' "$WORKDIR/g1_adopt.out"
  fi

  # AC-0043: the adopt output must suppress the intermediate export-framework
  # cold-start pointer and end with the actionable next-step lines.
  if ! grep -q 'Created: an agentic management plane initialized from AgenticCore release' "$WORKDIR/g1_adopt.out" 2>/dev/null; then
    pass_case "AC-0043 (Group1): adopt.sh suppresses export-framework intermediate cold-start block"
  else
    fail_case "AC-0043 (Group1): adopt.sh suppresses export-framework intermediate cold-start block"
    sed 's/^/  /' "$WORKDIR/g1_adopt.out" | tail -60
  fi
  g1_last_line="$(awk 'NF{last=$0} END{print last}' "$WORKDIR/g1_adopt.out" 2>/dev/null | tr -d '\r')"
  if [ "$g1_last_line" = '  Say: "Lead-engineer, session open"' ]; then
    pass_case "AC-0043 (Group1): adopt.sh final line is the actionable next-step prompt"
  else
    fail_case "AC-0043 (Group1): adopt.sh final line is the actionable next-step prompt (got: $g1_last_line)"
    tail -30 "$WORKDIR/g1_adopt.out" | sed 's/^/  /'
  fi

  # AC-0044: adopt.sh must surface the agent skill for carrying project contexts.
  if grep -q 'ac-project-context-migration' "$WORKDIR/g1_adopt.out" 2>/dev/null; then
    pass_case "AC-0044 (Group1): adopt.sh final output surfaces ac-project-context-migration"
  else
    fail_case "AC-0044 (Group1): adopt.sh final output surfaces ac-project-context-migration"
    tail -40 "$WORKDIR/g1_adopt.out" | sed 's/^/  /'
  fi

  # AC-0047: fresh adoption provisions the sibling .00 HIL workspace (Step 9),
  # records it in bench-registry.yaml with a real date, and writes the Pattern H
  # overlay backup + SHA256 journal.
  G1_HIL_TARGET="$G1_PARENT/my-project.00"
  if [ -d "$G1_HIL_TARGET" ] \
     && [ -f "$G1_HIL_TARGET/AGENT.md" ] \
     && [ -f "$G1_HIL_TARGET/opencode.json" ] \
     && grep -q 'hil-assistant' "$G1_HIL_TARGET/AGENT.md" 2>/dev/null \
     && grep -q '"default_agent"[[:space:]]*:[[:space:]]*"hil-assistant"' "$G1_HIL_TARGET/opencode.json" 2>/dev/null \
     && [ -f "$G1_HIL_TARGET/.bench/assignment.md" ]; then
    pass_case "AC-0047 (Group1): adopt.sh provisions sibling .00 HIL workspace (Pattern H, hil-assistant, assignment)"
  else
    fail_case "AC-0047 (Group1): adopt.sh provisions sibling .00 HIL workspace (Pattern H, hil-assistant, assignment)"
    grep -n -E 'Step 9|\.00|HIL|provision' "$WORKDIR/g1_adopt.out" | tail -30 | sed 's/^/  /'
  fi

  G1_REGISTRY="$G1_ABS_TARGET/bench-registry.yaml"
  g1_00_created=""
  if [ -f "$G1_REGISTRY" ]; then
    g1_00_created="$(awk '/^  - id: "\.00"/{f=1; next} f && /^  - id:/{exit} f && /created:/{print $2; exit}' "$G1_REGISTRY" | tr -d '"' || true)"
  fi
  if [ -n "$g1_00_created" ] && printf '%s\n' "$g1_00_created" | grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' \
     && grep -q '^  - id: "\.00"' "$G1_REGISTRY" \
     && awk '/^  - id: "\.00"/{f=1; next} f && /^  - id:/{exit} f && /locked: true/{found=1} END{exit !found}' "$G1_REGISTRY" \
     && ! grep -v '^[[:space:]]*#' "$G1_REGISTRY" | grep -q 'YYYY-MM-DD'; then
    pass_case "AC-0047 (Group1): bench-registry.yaml records .00 locked:true with real created date (no placeholder)"
  else
    fail_case "AC-0047 (Group1): bench-registry.yaml records .00 locked:true with real created date (no placeholder)"
    sed 's/^/  /' "$G1_REGISTRY" 2>/dev/null | tail -40
  fi

  if [ -f "$G1_HIL_TARGET/.bench/overlay-backup/AGENT.md.orig" ] \
     && [ -f "$G1_HIL_TARGET/.bench/overlay-backup/opencode.json.orig" ] \
     && [ -f "$G1_HIL_TARGET/.bench/overlay-backup/SHA256SUMS" ] \
     && grep -q 'AGENT.md.orig' "$G1_HIL_TARGET/.bench/overlay-backup/SHA256SUMS" \
     && grep -q 'opencode.json.orig' "$G1_HIL_TARGET/.bench/overlay-backup/SHA256SUMS"; then
    pass_case "AC-0047 (Group1): Pattern H overlay backup + SHA256 journal present in .00/.bench/overlay-backup"
  else
    fail_case "AC-0047 (Group1): Pattern H overlay backup + SHA256 journal present in .00/.bench/overlay-backup"
    ls -la "$G1_HIL_TARGET/.bench/overlay-backup" 2>&1 | sed 's/^/  /'
  fi

  # AC-0049: adoption preflights every manifest MCP server including rag-docs.
  if grep -q '\[ok\] rag-docs ' "$WORKDIR/g1_adopt.out" 2>/dev/null \
     && grep -q '\[ok\] review-ledger-security ' "$WORKDIR/g1_adopt.out" 2>/dev/null \
     && grep -q '\[ok\] review-ledger-reviews ' "$WORKDIR/g1_adopt.out" 2>/dev/null; then
    pass_case "AC-0049 (Group1): adopt.sh preflights all three MCP servers initialize (rag-docs + review-ledger)"
  else
    fail_case "AC-0049 (Group1): adopt.sh preflights all three MCP servers initialize (rag-docs + review-ledger)"
    grep -n -E 'MCP|rag-docs|review-ledger|initialize' "$WORKDIR/g1_adopt.out" | tail -30 | sed 's/^/  /'
  fi

  # AC-0048: Step 9 working-tree cleanup commits adoption-generated tracked
  # changes in .01 (registry + adapter outputs), leaving the tree clean.
  g1_status="$(git -C "$G1_ABS_TARGET" status --porcelain 2>/dev/null || echo 'git-status-error')"
  g1_head_subject="$(git -C "$G1_ABS_TARGET" log -1 --format=%s 2>/dev/null || true)"
  g1_head_registry="$(git -C "$G1_ABS_TARGET" show HEAD:bench-registry.yaml 2>/dev/null || true)"
  if [ -z "$g1_status" ] \
     && printf '%s\n' "$g1_head_registry" | grep -q '^  - id: "\.00"' \
     && printf '%s\n' "$g1_head_subject" | grep -q 'register \.00 HIL workspace'; then
    pass_case "AC-0048 (Group1): Step 9 cleanup commits .00 registry entry and leaves .01 working tree clean"
  else
    fail_case "AC-0048 (Group1): Step 9 cleanup commits .00 registry entry and leaves .01 working tree clean"
    echo "  status: $g1_status"
    echo "  HEAD subject: $g1_head_subject"
    echo "  HEAD registry has .00: $(printf '%s\n' "$g1_head_registry" | grep -c '^  - id: "\.00"' || true)"
  fi

  echo ""
  echo "-- Group 2: TC-084 - adopt.sh with ABSOLUTE --target (no regression) --"

  G2_BASE="$WORKDIR/g2_absolute_target"
  G2_ABS_TARGET="$G2_BASE.01"

  bash "$ADOPT_SCRIPT" \
    --target "$G2_BASE" \
    --slug TESTABS \
    --tool opencode \
    --profile openai-reasoning \
    --yes \
    > "$WORKDIR/g2_adopt.out" 2>&1 || true

  if grep -q 'No such file or directory' "$WORKDIR/g2_adopt.out" 2>/dev/null; then
    fail_case "TC-084 (Group2): ABSOLUTE --target: no 'No such file or directory' from Steps 6-7"
    sed 's/^/  /' "$WORKDIR/g2_adopt.out"
  else
    pass_case "TC-084 (Group2): ABSOLUTE --target: no 'No such file or directory' from Steps 6-7"
  fi

  if [ -f "$G2_ABS_TARGET/framework-version.txt" ]; then
    pass_case "TC-084 (Group2): ABSOLUTE --target: framework-version.txt present (export succeeded)"
  else
    fail_case "TC-084 (Group2): ABSOLUTE --target: framework-version.txt present (export succeeded)"
    sed 's/^/  /' "$WORKDIR/g2_adopt.out"
  fi

  # AC-0048: --profile differing from the exported default causes adapter output
  # (start-opencode.sh) to be modified; Step 9 cleanup must commit it (no dirty
  # tracked files left), and .00 is still provisioned/recorded.
  g2_status="$(git -C "$G2_ABS_TARGET" status --porcelain 2>/dev/null || echo 'git-status-error')"
  g2_head_start="$(git -C "$G2_ABS_TARGET" show HEAD:start-opencode.sh 2>/dev/null || true)"
  if [ -z "$g2_status" ] \
     && [ -d "$G2_BASE.00" ] \
     && printf '%s\n' "$g2_head_start" | grep -q 'openai-reasoning'; then
    pass_case "AC-0048 (Group2): profile-changed adapter output committed by Step 9 cleanup (.01 clean)"
  else
    fail_case "AC-0048 (Group2): profile-changed adapter output committed by Step 9 cleanup (.01 clean)"
    echo "  status: $g2_status"
    echo "  .00 exists: $([ -d "$G2_BASE.00" ] && echo yes || echo no)"
    printf '%s\n' "$g2_head_start" | grep 'AGENTICCORE_PROFILE' | sed 's/^/  /' || true
  fi

  echo ""
  echo "-- Group 8: AC-0047 - existing sibling .00 is refused without overwrite --"
  G8_PARENT="$WORKDIR/g8_existing_00"
  mkdir -p "$G8_PARENT/my-project.00"
  G8_SENTINEL="$G8_PARENT/my-project.00/preexisting-sentinel.txt"
  printf 'keep-me\n' > "$G8_SENTINEL"
  g8_rc=0
  bash "$ADOPT_SCRIPT" --target "$G8_PARENT/my-project" --slug TESTEXIST --tool none --yes \
    > "$WORKDIR/g8_adopt.out" 2>&1 || g8_rc=$?
  if [ "$g8_rc" -eq 8 ] \
     && grep -q 'already exists' "$WORKDIR/g8_adopt.out" \
     && [ -f "$G8_SENTINEL" ] \
     && [ "$(cat "$G8_SENTINEL")" = "keep-me" ] \
     && [ ! -f "$G8_PARENT/my-project.00/.bench/assignment.md" ]; then
    pass_case "AC-0047 (Group8): existing sibling .00 refused (exit 8), untouched, not provisioned"
  else
    fail_case "AC-0047 (Group8): existing sibling .00 refused (exit 8), untouched, not provisioned (rc=$g8_rc)"
    tail -40 "$WORKDIR/g8_adopt.out" | sed 's/^/  /'
  fi
  G8_REGISTRY="$G8_PARENT/my-project.01/bench-registry.yaml"
  if [ -f "$G8_REGISTRY" ] && ! grep -q '^  - id: "\.00"' "$G8_REGISTRY"; then
    pass_case "AC-0047 (Group8): refused .00 not recorded in bench-registry.yaml"
  else
    fail_case "AC-0047 (Group8): refused .00 not recorded in bench-registry.yaml"
    sed 's/^/  /' "$G8_REGISTRY" 2>/dev/null | tail -30
  fi

  echo ""
  echo "-- Group 9: AC-0048 - Step 9 cleanup leaves Flow B untracked customer files untouched --"
  G9_BASE="$WORKDIR/g9_base"
  G9_TARGET="$G9_BASE.01"
  mkdir -p "$G9_TARGET"
  (
    cd "$G9_TARGET"
    git init -q
    printf 'app\n' > app.txt
    git add app.txt
    git -c user.name=Test -c user.email=test@example.invalid commit -q -m "init customer repo"
    printf 'customer notes\n' > customer-notes.txt
  )
  g9_rc=0
  bash "$ADOPT_SCRIPT" --target "$G9_BASE" --slug TESTFLOWB --flow rehome \
    --tool none --yes --force > "$WORKDIR/g9_adopt.out" 2>&1 || g9_rc=$?
  g9_tracked_status="$(git -C "$G9_TARGET" status --porcelain --untracked-files=no 2>/dev/null || echo 'err')"
  g9_customer_status="$(git -C "$G9_TARGET" status --porcelain -- customer-notes.txt 2>/dev/null || true)"
  if [ "$g9_rc" -eq 0 ] \
     && [ "$g9_tracked_status" = "" ] \
     && [ "$g9_customer_status" = "?? customer-notes.txt" ] \
     && [ -d "$G9_BASE.00" ] \
     && git -C "$G9_TARGET" show HEAD:bench-registry.yaml 2>/dev/null | grep -q '^  - id: "\.00"'; then
    pass_case "AC-0048 (Group9): Flow B cleanup commits managed tracked changes, leaves customer file untracked/untouched, .00 recorded"
  else
    fail_case "AC-0048 (Group9): Flow B cleanup commits managed tracked changes, leaves customer file untracked/untouched, .00 recorded (rc=$g9_rc)"
    echo "  tracked status: $g9_tracked_status"
    echo "  customer status: $g9_customer_status"
    tail -40 "$WORKDIR/g9_adopt.out" | sed 's/^/  /'
  fi

  echo ""
  echo "-- Group 10: AC-0050 - adopt.sh --migrate-projects validation/pass-through --"
  G10_PRIOR="$WORKDIR/g10_prior"
  mkdir -p "$G10_PRIOR/projects/acme"
  cat > "$G10_PRIOR/projects/acme/index.md" <<'EOF'
---
schema_version: "1.0"
id: CTX-acme
kind: context
title: Acme Project
purpose: customer-engineering
status: active
---

# Acme Project
EOF
  cat > "$G10_PRIOR/projects/acme/legacy.md" <<'EOF'
---
document_type: activity
category: Reference
---

# Legacy Project Note

[broken project link](missing.md)
[customer code](../../../../customer/code.py)
EOF
  cat > "$G10_PRIOR/projects/acme/secret.md" <<'EOF'
TOKEN ghp_ABCDEFGHIJKLMNOPQRSTUVWX
EOF
  G10_BASE="$WORKDIR/g10_migrate"
  g10_rc=0
  bash "$ADOPT_SCRIPT" --target "$G10_BASE" --slug TESTMIG --tool none --yes \
    --migrate-projects "$G10_PRIOR" --migrate-exclude 'acme/secret.md' \
    > "$WORKDIR/g10_adopt.out" 2>&1 || g10_rc=$?
  if [ "$g10_rc" -eq 0 ] \
     && [ -f "$G10_BASE.01/mddocs/projects/acme/index.md" ] \
     && cmp -s "$G10_PRIOR/projects/acme/legacy.md" "$G10_BASE.01/mddocs/projects/acme/legacy.md" \
     && [ ! -e "$G10_BASE.01/mddocs/projects/acme/secret.md" ] \
     && [ -f "$G10_BASE.01/mddocs/projects/migration-manifest.yaml" ] \
     && [ -f "$G10_BASE.01/mddocs/projects/acme/migration.manifest.yaml" ] \
     && grep -q 'Preparing target Python environment for project migration' "$WORKDIR/g10_adopt.out" 2>/dev/null \
     && grep -q 'Acme Project' "$G10_BASE.01/mddocs/projects/index.md" 2>/dev/null \
     && [ -d "$G10_BASE.00" ] \
     && [ -z "$(git -C "$G10_BASE.01" status --porcelain 2>/dev/null)" ]; then
    pass_case "AC-0051 (Group10): adopt.sh --migrate-projects preserve-copies raw project content, excludes --migrate-exclude, writes provenance, provisions .00, leaves clean tree"
  else
    fail_case "AC-0051 (Group10): adopt.sh --migrate-projects preserve-copies raw project content, excludes --migrate-exclude, writes provenance, provisions .00, leaves clean tree (rc=$g10_rc)"
    tail -60 "$WORKDIR/g10_adopt.out" | sed 's/^/  /'
  fi

  # Invalid source rejected before any mutation.
  G10_BAD="$WORKDIR/g10_bad_target"
  g10_bad_rc=0
  bash "$ADOPT_SCRIPT" --target "$G10_BAD" --slug BAD --tool none --yes \
    --migrate-projects "$WORKDIR/does-not-exist" > "$WORKDIR/g10_bad.out" 2>&1 || g10_bad_rc=$?
  if [ "$g10_bad_rc" -ne 0 ] \
     && grep -qi 'source not found' "$WORKDIR/g10_bad.out" \
     && [ ! -e "$G10_BAD.01" ] && [ ! -e "$G10_BAD.00" ]; then
    pass_case "AC-0050 (Group10): invalid migration source rejected before mutation"
  else
    fail_case "AC-0050 (Group10): invalid migration source rejected before mutation (rc=$g10_bad_rc)"
    tail -30 "$WORKDIR/g10_bad.out" | sed 's/^/  /'
  fi

  # Confirmation shows migration source for HIL acknowledgment ('n' aborts).
  G10_CONFIRM="$WORKDIR/g10_confirm_target"
  g10_confirm_rc=0
  printf 'n\n' | bash "$ADOPT_SCRIPT" --target "$G10_CONFIRM" --slug CONFIRM \
    --tool none --migrate-projects "$G10_PRIOR" > "$WORKDIR/g10_confirm.out" 2>&1 || g10_confirm_rc=$?
  if [ "$g10_confirm_rc" -ne 0 ] \
     && grep -q 'Migrate projects:' "$WORKDIR/g10_confirm.out" \
     && grep -Fq "$G10_PRIOR" "$WORKDIR/g10_confirm.out" \
     && [ ! -e "$G10_CONFIRM.01" ]; then
    pass_case "AC-0050 (Group10): target confirmation displays migration source; 'n' aborts without creating target"
  else
    fail_case "AC-0050 (Group10): target confirmation displays migration source; 'n' aborts without creating target (rc=$g10_confirm_rc)"
    sed 's/^/  /' "$WORKDIR/g10_confirm.out" | tail -30
  fi

  # Reject combination with --flow rehome, --regen, or existing git (Flow B) target.
  G10_RH="$WORKDIR/g10_rehome_target"
  g10_rh_rc=0
  bash "$ADOPT_SCRIPT" --target "$G10_RH" --slug RH --flow rehome --tool none --yes \
    --migrate-projects "$G10_PRIOR" > "$WORKDIR/g10_rehome.out" 2>&1 || g10_rh_rc=$?
  G10_RG="$WORKDIR/g10_regen_target"
  g10_rg_rc=0
  bash "$ADOPT_SCRIPT" --target "$G10_RG" --slug RG --regen --tool none --yes \
    --migrate-projects "$G10_PRIOR" > "$WORKDIR/g10_regen.out" 2>&1 || g10_rg_rc=$?
  if [ "$g10_rh_rc" -ne 0 ] && grep -qi 'Flow A' "$WORKDIR/g10_rehome.out" \
     && [ "$g10_rg_rc" -ne 0 ] && grep -qi 'cannot be combined with --regen' "$WORKDIR/g10_regen.out"; then
    pass_case "AC-0050 (Group10): --migrate-projects rejected with --flow rehome and --regen"
  else
    fail_case "AC-0050 (Group10): --migrate-projects rejected with --flow rehome and --regen"
    sed 's/^/  /' "$WORKDIR/g10_rehome.out" | tail -15
    sed 's/^/  /' "$WORKDIR/g10_regen.out" | tail -15
  fi

  # Dry-run reports migration without creating target/.00 or writing source.
  G10_DRY="$WORKDIR/g10_dry_target"
  g10_dry_rc=0
  bash "$ADOPT_SCRIPT" --target "$G10_DRY" --slug DRY --tool none --yes --dry-run \
    --migrate-projects "$G10_PRIOR" --migrate-exclude 'acme/secret.md' \
    > "$WORKDIR/g10_dry.out" 2>&1 || g10_dry_rc=$?
  if [ "$g10_dry_rc" -eq 0 ] \
     && grep -q 'would migrate project contexts' "$WORKDIR/g10_dry.out" \
     && grep -q 'would exclude from migration: acme/secret.md' "$WORKDIR/g10_dry.out" \
     && [ ! -e "$G10_DRY.01" ] && [ ! -e "$G10_DRY.00" ]; then
    pass_case "AC-0050 (Group10): --dry-run reports --migrate-projects with zero side effects"
  else
    fail_case "AC-0050 (Group10): --dry-run reports --migrate-projects with zero side effects (rc=$g10_dry_rc)"
    tail -40 "$WORKDIR/g10_dry.out" | sed 's/^/  /'
  fi
else
  echo "-- Group 1-2: SKIPPED (--skip-e2e) --"
fi

# ---------------------------------------------------------------------------
# Group 3 - TC-085 (a): --target omitted in non-interactive mode must fail
# clearly (stdin redirected from /dev/null, not a TTY).
# ---------------------------------------------------------------------------
echo ""
echo "-- Group 3: TC-085(b) - --target omitted + non-interactive: fails clearly --"

# adopt.sh: --target omitted, stdin is /dev/null (not a TTY) → exit 1, clear message
g3_adopt_rc=0
bash "$ADOPT_SCRIPT" --slug TEST < /dev/null > "$WORKDIR/g3_adopt.out" 2>&1 || g3_adopt_rc=$?
if [ "$g3_adopt_rc" -ne 0 ] && grep -qi 'required\|non-interactive\|not a tty' "$WORKDIR/g3_adopt.out" 2>/dev/null; then
  pass_case "TC-085(b) adopt.sh: --target omitted + non-interactive: exits non-zero with clear message"
else
  fail_case "TC-085(b) adopt.sh: --target omitted + non-interactive: exits non-zero with clear message (rc=$g3_adopt_rc)"
  sed 's/^/  /' "$WORKDIR/g3_adopt.out"
fi

# export-framework.sh: --target omitted, stdin is /dev/null → exit 1, clear message
g3_export_rc=0
bash "$EXPORT_SCRIPT" --slug TEST < /dev/null > "$WORKDIR/g3_export.out" 2>&1 || g3_export_rc=$?
if [ "$g3_export_rc" -ne 0 ] && grep -qi 'required\|non-interactive\|not a tty' "$WORKDIR/g3_export.out" 2>/dev/null; then
  pass_case "TC-085(b) export-framework.sh: --target omitted + non-interactive: exits non-zero with clear message"
else
  fail_case "TC-085(b) export-framework.sh: --target omitted + non-interactive: exits non-zero with clear message (rc=$g3_export_rc)"
  sed 's/^/  /' "$WORKDIR/g3_export.out"
fi

# ---------------------------------------------------------------------------
# Group 4 - TC-085 (c): --target supplied but confirmation aborts when input
# is 'n'. The confirmation prompt must surface the target path before mkdir -p.
# ---------------------------------------------------------------------------
echo ""
echo "-- Group 4: TC-085(c) - --target supplied: confirmation surfaces path, 'n' aborts --"

G4_TARGET="$WORKDIR/g4_should_not_exist"

# Feed 'n' as confirmation → must abort non-zero, directory must NOT be created
g4_adopt_rc=0
printf 'n\n' | bash "$ADOPT_SCRIPT" --target "$G4_TARGET" --slug TEST \
  > "$WORKDIR/g4_adopt_abort.out" 2>&1 || g4_adopt_rc=$?

if [ "$g4_adopt_rc" -ne 0 ]; then
  pass_case "TC-085(c) adopt.sh: confirmation 'n' causes non-zero exit"
else
  fail_case "TC-085(c) adopt.sh: confirmation 'n' causes non-zero exit (rc=$g4_adopt_rc)"
  sed 's/^/  /' "$WORKDIR/g4_adopt_abort.out"
fi

if [ ! -d "$G4_TARGET" ]; then
  pass_case "TC-085(c) adopt.sh: confirmation 'n' does NOT create the target directory"
else
  fail_case "TC-085(c) adopt.sh: confirmation 'n' does NOT create the target directory (dir was created: $G4_TARGET)"
fi

# The confirmation output must show the target path
if grep -q "$G4_TARGET" "$WORKDIR/g4_adopt_abort.out" 2>/dev/null; then
  pass_case "TC-085(c) adopt.sh: confirmation output includes the target path (adopter sees what would be created)"
else
  fail_case "TC-085(c) adopt.sh: confirmation output includes the target path"
  sed 's/^/  /' "$WORKDIR/g4_adopt_abort.out"
fi

# Same for export-framework.sh run directly
G4E_TARGET="$WORKDIR/g4e_should_not_exist"
g4e_rc=0
printf 'n\n' | bash "$EXPORT_SCRIPT" --target "$G4E_TARGET" --slug TEST \
  > "$WORKDIR/g4_export_abort.out" 2>&1 || g4e_rc=$?

if [ "$g4e_rc" -ne 0 ]; then
  pass_case "TC-085(c) export-framework.sh: confirmation 'n' causes non-zero exit"
else
  fail_case "TC-085(c) export-framework.sh: confirmation 'n' causes non-zero exit (rc=$g4e_rc)"
  sed 's/^/  /' "$WORKDIR/g4_export_abort.out"
fi

if [ ! -d "$G4E_TARGET" ]; then
  pass_case "TC-085(c) export-framework.sh: confirmation 'n' does NOT create the target directory"
else
  fail_case "TC-085(c) export-framework.sh: confirmation 'n' does NOT create the target directory (dir was created: $G4E_TARGET)"
fi

# ---------------------------------------------------------------------------
# Group 5 - TC-085: -y/--yes skips the confirmation prompt and proceeds.
# Verifies only that the flag is accepted (non-zero exit other than 1
# means arg parse failed, not confirmation blocked); we don't need a full
# export here - use --dry-run to avoid creating real state.
# ---------------------------------------------------------------------------
echo ""
echo "-- Group 5: TC-085 - -y/--yes flag accepted, --dry-run proceeds without confirm --"

G5_TARGET="$WORKDIR/g5_dry_run_target"

# adopt.sh --dry-run with --yes: must not hang, must not fail on unknown flag
g5_adopt_rc=0
bash "$ADOPT_SCRIPT" --target "$G5_TARGET" --slug TEST --dry-run --yes \
  > "$WORKDIR/g5_adopt_dryrun.out" 2>&1 || g5_adopt_rc=$?
if [ "$g5_adopt_rc" -eq 0 ]; then
  pass_case "TC-085 adopt.sh: --yes accepted, --dry-run exits 0 without confirmation hang"
else
  fail_case "TC-085 adopt.sh: --yes accepted, --dry-run exits 0 without confirmation hang (rc=$g5_adopt_rc)"
  sed 's/^/  /' "$WORKDIR/g5_adopt_dryrun.out"
fi

# export-framework.sh --dry-run with --yes
g5_export_rc=0
bash "$EXPORT_SCRIPT" --target "$G5_TARGET" --slug TEST --dry-run --yes \
  > "$WORKDIR/g5_export_dryrun.out" 2>&1 || g5_export_rc=$?
if [ "$g5_export_rc" -eq 0 ]; then
  pass_case "TC-085 export-framework.sh: --yes accepted, --dry-run exits 0 without confirmation hang"
else
  fail_case "TC-085 export-framework.sh: --yes accepted, --dry-run exits 0 without confirmation hang (rc=$g5_export_rc)"
  sed 's/^/  /' "$WORKDIR/g5_export_dryrun.out"
fi

# --dry-run alone (no --yes) must also not confirm/hang (confirm skipped for dry-run)
g5_dryrun_only_rc=0
bash "$ADOPT_SCRIPT" --target "$G5_TARGET" --slug TEST --dry-run \
  < /dev/null \
  > "$WORKDIR/g5_adopt_dryrun_nyes.out" 2>&1 || g5_dryrun_only_rc=$?
if [ "$g5_dryrun_only_rc" -eq 0 ]; then
  pass_case "TC-085 adopt.sh: --dry-run alone (no --yes) exits 0 without confirmation (dry-run skips mkdir confirm)"
else
  fail_case "TC-085 adopt.sh: --dry-run alone (no --yes) exits 0 without confirmation (rc=$g5_dryrun_only_rc)"
  sed 's/^/  /' "$WORKDIR/g5_adopt_dryrun_nyes.out"
fi

# AC-0047: dry-run must not create the .00 sibling workspace (or .01 target).
if [ ! -e "$WORKDIR/g5_dry_run_target.00" ] && [ ! -e "$WORKDIR/g5_dry_run_target.01" ]; then
  pass_case "AC-0047 (Group5): adopt.sh --dry-run creates neither .01 target nor .00 HIL workspace"
else
  fail_case "AC-0047 (Group5): adopt.sh --dry-run creates neither .01 target nor .00 HIL workspace"
  ls -ld "$WORKDIR"/g5_dry_run_target.* 2>&1 | sed 's/^/  /'
fi

# ---------------------------------------------------------------------------
# Group 6 - interactive --target suggestion must not duplicate the cwd basename
# (e.g. sandbox/sandbox). Suggestion is <workdir>/my-project, where workdir is
# cwd (or the clone's parent when invoked from inside the framework clone).
# ---------------------------------------------------------------------------
echo ""
echo "-- Group 6: --target prompt suggestion uses <workdir>/my-project --"

if command -v script >/dev/null 2>&1; then
  G6_DIR="$WORKDIR/g6_sandbox"
  mkdir -p "$G6_DIR"
  G6_EXPECTED="Suggested path:     $G6_DIR/my-project"

  g6_adopt_rc=0
  ( cd "$G6_DIR" && printf '\n' | timeout 20 script -qec \
      "bash '$ADOPT_SCRIPT' --slug TEST --tool none --dry-run" /dev/null ) \
      > "$WORKDIR/g6_adopt.out" 2>&1 || g6_adopt_rc=$?
  if [ "$g6_adopt_rc" -eq 0 ] && grep -Fq "$G6_EXPECTED" "$WORKDIR/g6_adopt.out" \
      && ! grep -Fq "Suggested path:     $G6_DIR/g6_sandbox" "$WORKDIR/g6_adopt.out"; then
    pass_case "Group6 adopt.sh: interactive suggestion is <workdir>/my-project (not sandbox/sandbox)"
  else
    fail_case "Group6 adopt.sh: interactive suggestion is <workdir>/my-project (not sandbox/sandbox)"
    sed 's/^/  /' "$WORKDIR/g6_adopt.out" | tail -40
  fi

  g6_export_rc=0
  ( cd "$G6_DIR" && printf '\n' | timeout 20 script -qec \
      "bash '$EXPORT_SCRIPT' --slug TEST --dry-run" /dev/null ) \
      > "$WORKDIR/g6_export.out" 2>&1 || g6_export_rc=$?
  if [ "$g6_export_rc" -eq 0 ] && grep -Fq "$G6_EXPECTED" "$WORKDIR/g6_export.out" \
      && ! grep -Fq "Suggested path:     $G6_DIR/g6_sandbox" "$WORKDIR/g6_export.out"; then
    pass_case "Group6 export-framework.sh: interactive suggestion is <workdir>/my-project (not sandbox/sandbox)"
  else
    fail_case "Group6 export-framework.sh: interactive suggestion is <workdir>/my-project (not sandbox/sandbox)"
    sed 's/^/  /' "$WORKDIR/g6_export.out" | tail -40
  fi
else
  echo "SKIP: 'script' not available - cannot simulate a TTY for prompt suggestion test"
fi

# ---------------------------------------------------------------------------
# Group 7 - AC-0044: adoption help surfaces the agent migration skill and the
# implicit destination (no --destination flag).
# ---------------------------------------------------------------------------
echo ""
echo "-- Group 7: AC-0044 - adoption help surfaces ac-project-context-migration --"

g7_adopt_help="$(bash "$ADOPT_SCRIPT" --help 2>&1 || true)"
if printf '%s\n' "$g7_adopt_help" | grep -q 'ac-project-context-migration'; then
  pass_case "AC-0044 (Group7): adopt.sh --help surfaces ac-project-context-migration"
else
  fail_case "AC-0044 (Group7): adopt.sh --help surfaces ac-project-context-migration"
  printf '%s\n' "$g7_adopt_help" | sed 's/^/  /'
fi

g7_export_help="$(bash "$EXPORT_SCRIPT" --help 2>&1 || true)"
if printf '%s\n' "$g7_export_help" | grep -q 'ac-project-context-migration' \
    && printf '%s\n' "$g7_export_help" | grep -q 'no --destination flag'; then
  pass_case "AC-0044 (Group7): export-framework.sh --help surfaces the skill and implicit destination"
else
  fail_case "AC-0044 (Group7): export-framework.sh --help surfaces the skill and implicit destination"
  printf '%s\n' "$g7_export_help" | sed 's/^/  /'
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
echo ""
echo "=================================================================="
printf 'Results: %d passed, %d failed\n' "$PASS" "$FAIL"
if [ "${#FAILED_CASES[@]}" -gt 0 ]; then
  echo "Failed cases:"
  for c in "${FAILED_CASES[@]}"; do
    printf '  - %s\n' "$c"
  done
fi
echo "=================================================================="

if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
exit 0
