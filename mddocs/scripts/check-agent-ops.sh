#!/usr/bin/env bash
# check-agent-ops.sh - Agent-Ops observability report (ADR-0037 Decision B).
#
# On-demand, REPORT-ONLY. Reads the canonical event log (_scratch/events/*.jsonl),
# computes Agent-Ops metrics from the runtime.eval module, and prints a report
# grouped by backend / profile (so cross-backend A/B is a clean comparison).
# It never fails or blocks a commit/merge/release - the SLIs are provisional and
# advisory until promoted to a hard gate.
#
# USAGE
#   check-agent-ops.sh [--events <dir>] [--summary-only]
#
# ARGUMENTS
#   --events <dir>    Event-log directory (default: _scratch/events)
#   --summary-only    Suppress per-group detail; print only the verdict line
#   -h, --help        Show this help and exit
#
# EXIT CODES
#   0  Always (report-only)
set -eu

EVENTS_DIR="_scratch/events"
SUMMARY_ONLY=0

usage() {
  cat >&2 << 'EOF'
Usage: check-agent-ops.sh [--events <dir>] [--summary-only]

On-demand Agent-Ops observability (report-only). Reads the canonical event log
and reports reliability metrics grouped by backend/profile.

  --events <dir>    Event-log directory (default: _scratch/events)
  --summary-only    Print only the verdict line
  -h, --help        Show this help and exit

Exit is always 0 - advisory only (provisional SLIs; no gate enforced).
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --events) EVENTS_DIR="$2"; shift 2 ;;
    --summary-only) SUMMARY_ONLY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; usage; exit 1 ;;
  esac
done

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$REPO_ROOT"

# Resolve the events dir relative to the repo (or absolute).
case "$EVENTS_DIR" in
  /*) EVENT_ABS="$EVENTS_DIR" ;;
  *)  EVENT_ABS="$REPO_ROOT/$EVENTS_DIR" ;;
esac

python3 - "$EVENT_ABS" "$SUMMARY_ONLY" << 'PY'
import sys, glob, json, os
from pathlib import Path

events_dir = Path(sys.argv[1])
summary_only = sys.argv[2] == "1"

# Import the runtime eval surface; degrade gracefully if unavailable.
try:
    from runtime.eval import compute_metrics, report, verify_schema
except Exception as exc:  # runtime package or deps missing -> degrade
    print(f"WARN: Agent-Ops eval unavailable ({exc}); showing raw event count only.")
    print(f"==> Agent-Ops: {len(list(events_dir.glob('*.jsonl')))} event file(s) under {events_dir}")
    sys.exit(0)

events = []
for f in sorted(events_dir.glob("*.jsonl")):
    try:
        for line in f.open(encoding="utf-8"):
            line = line.strip()
            if line:
                events.append(json.loads(line))
    except Exception:
        continue   # never block on a malformed log - report-only

metrics = compute_metrics(events)
if summary_only:
    groups = len(metrics)
    print(f"==> Agent-Ops: {len(events)} event(s) in {groups} backend/profile group(s) (report-only)")
else:
    print(report(metrics), end="")
    schema_errors = verify_schema(events)
    if schema_errors:
        print(f"  schema-validity: {len(schema_errors)} violation(s) [WARN] (advisory, not enforced)")
        for err in schema_errors[:10]:
            print(f"    - {err}")
        if len(schema_errors) > 10:
            print(f"    ... and {len(schema_errors) - 10} more")
PY

exit 0
