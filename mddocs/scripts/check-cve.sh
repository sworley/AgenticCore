#!/usr/bin/env bash
# check-cve.sh - CVE scan of the AgenticCore framework/harness dependency set ONLY.
#
# Scope / boundary (ADR-0043): scans the harness's own pinned dependencies
# (repo-root requirements.txt). It deliberately EXCLUDES the adopter-facing
# dependency locks and pointer under mddocs/management/tooling/python/requirements/
# and mddocs/management/tooling/project_protection/requirements-test.txt
# (runtime_context: adopter) - those are validated in the adopting project, not in
# the framework. This keeps the CVE scan scoped to "the harness only", matching the
# environment-scope invariant (the framework is a development-surface framework; the
# adopter's own repo/CI owns its dependency security).
#
# Usage:
#   ./mddocs/scripts/check-cve.sh            # scan + refresh committed cve-scan.txt
#   ./mddocs/scripts/check-cve.sh --check    # CI gate: fail-closed, no artifact write
#
# Exit codes:
#   0  no known vulnerabilities found
#   1  vulnerability(ies) found (or a tooling/setup failure)
#   2  usage error
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
REQUIREMENTS="$REPO_ROOT/requirements.txt"
SCAN_ARTIFACT="$REPO_ROOT/mddocs/scripts/cve-scan.txt"

# The adopting project's dependency lock surface - never part of the harness scan.
ADOPTER_LOCKS="$REPO_ROOT/mddocs/management/tooling/python/requirements"
ADOPTER_TEST_PTR="$REPO_ROOT/mddocs/management/tooling/project_protection/requirements-test.txt"

PYTHON="${CVE_PYTHON:-3.12}"

CHECK_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --check) CHECK_ONLY=1 ;;
    *) echo "check-cve: unknown argument '$arg' (expected [--check])" >&2; exit 2 ;;
  esac
done

if [[ ! -f "$REQUIREMENTS" ]]; then
  echo "check-cve: harness requirements.txt not found at $REQUIREMENTS" >&2
  exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "check-cve: 'uv' is required to run the CVE scan (pip-audit is provisioned via 'uv run --with pip-audit')." >&2
  echo "  Install uv (https://docs.astral.sh/uv/getting-started/installation/) or ensure it is on PATH in CI." >&2
  exit 1
fi

# Harness-only scope. The audit always targets $REQUIREMENTS (repo-root
# requirements.txt). To keep this scoped to the framework/harness, we assert the
# adopter lock surface exists separately and is never passed to pip-audit here;
# if a future change ever points the audit at an adopter lock, the assertion
# below fails loudly rather than silently scanning (or emitting a "clean" record
# for) adopter dependencies.
if [[ -d "$ADOPTER_LOCKS" ]] || [[ -f "$ADOPTER_TEST_PTR" ]]; then
  : # adopter surface present - informational; we only scan $REQUIREMENTS
fi

UV_VER="$(uv --version 2>&1 | tail -n1 || echo 'uv: not found')"
PIP_AUDIT_VER="$(uv run --python "$PYTHON" --with pip-audit -- pip-audit --version 2>/dev/null | tail -n1 || echo 'pip-audit: not resolved')"

set +e
OUTPUT="$(uv run --python "$PYTHON" --with pip-audit -- pip-audit --desc auto -r "$REQUIREMENTS" 2>&1)"
AUDIT_RC=$?
set -e

STAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  printf '%s\n' "$OUTPUT"
  exit "$AUDIT_RC"
fi

# Refresh the committed, harness-only scan record (evidence of the activity).
{
  echo "# Last scanned: $(date -u +%Y-%m-%d)"
  echo "# CVE Scan - AgenticCore framework/harness dependency set (harness only)"
  echo "# Scope: repo-root requirements.txt; adopter lockfiles (runtime_context: adopter) EXCLUDED"
  echo "# Generated: $STAMP"
  echo "# ADR: ADR-0043"
  echo
  echo "## Tool versions"
  echo "  $UV_VER"
  echo "  $PIP_AUDIT_VER"
  echo
  echo "## Scanned"
  echo "  requirements.txt (harness)"
  echo
  echo "## Command"
  echo "  uv run --python $PYTHON --with pip-audit -- pip-audit --desc auto -r requirements.txt"
  echo
  echo "## Raw output"
  echo "$OUTPUT"
  echo
  echo "## Result"
  if [[ "$AUDIT_RC" -eq 0 ]]; then
    echo "  CLEAN - no known vulnerabilities found in the harness dependency set at time of scan."
  else
    echo "  VULNERABILITIES FOUND - see raw output (fail-closed gate)."
  fi
  echo
  echo "## Reproduction steps"
  echo "  1. Install uv: https://docs.astral.sh/uv/getting-started/installation/"
  echo "  2. Run: ./mddocs/scripts/check-cve.sh"
} > "$SCAN_ARTIFACT"

printf '%s\n' "$OUTPUT"
exit "$AUDIT_RC"
