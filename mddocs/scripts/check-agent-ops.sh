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
#   check-agent-ops.sh [--events <dir>] [--slis <path>] [--export <path>] [--summary-only]
#
# ARGUMENTS
#   --events <dir>    Event-log directory (default: _scratch/events)
#   --slis <path>     Per-backend/per-profile SLI override file (default:
#                     ./slis.yaml if present; global provisional defaults otherwise)
#   --export <path>   Write a PRIVACY-SAFE metrics-only JSON snapshot (aggregate
#                     rates/counts, no tool output/reasoning/content/session IDs)
#                     to <path> (use '-' for stdout). Safe to share from a
#                     severed adopter repo to the framework for SLI calibration.
#   --summary-only    Suppress per-group detail; print only the verdict line
#   -h, --help        Show this help and exit
#
# EXIT CODES
#   0  Always (report-only)
set -eu

EVENTS_DIR="_scratch/events"
SLIS_FILE=""
EXPORT_PATH=""
SUMMARY_ONLY=0

usage() {
  cat >&2 << 'EOF'
Usage: check-agent-ops.sh [--events <dir>] [--slis <path>] [--export <path>] [--summary-only]

On-demand Agent-Ops observability (report-only). Reads the canonical event log
and reports reliability metrics grouped by backend/profile.

  --events <dir>    Event-log directory (default: _scratch/events)
  --slis <path>     Per-backend/per-profile SLI override file (default:
                    ./slis.yaml if present; global provisional defaults otherwise)
  --export <path>   Write a privacy-safe metrics-only JSON snapshot (no tool
                    output / reasoning / content / session IDs) to <path> or '-'
  --summary-only    Print only the verdict line
  -h, --help        Show this help and exit

Exit is always 0 - advisory only (provisional SLIs; no gate enforced).
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --events) EVENTS_DIR="$2"; shift 2 ;;
    --slis) SLIS_FILE="$2"; shift 2 ;;
    --export) EXPORT_PATH="$2"; shift 2 ;;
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

# Resolve the SLI override file: explicit --slis wins, else ./slis.yaml in the
# repo root if it exists (a missing file simply means global defaults apply).
if [ -z "$SLIS_FILE" ] && [ -f "$REPO_ROOT/slis.yaml" ]; then
  SLIS_FILE="$REPO_ROOT/slis.yaml"
fi
case "$SLIS_FILE" in
  /*) SLIS_ABS="$SLIS_FILE" ;;
  "") SLIS_ABS="" ;;
  *)  SLIS_ABS="$REPO_ROOT/$SLIS_FILE" ;;
esac

python3 - "$EVENT_ABS" "$SUMMARY_ONLY" "$SLIS_ABS" "$EXPORT_PATH" << 'PY'
import sys, glob, json, os
from pathlib import Path

events_dir = Path(sys.argv[1])
summary_only = sys.argv[2] == "1"
slis_path = sys.argv[3]
export_path = sys.argv[4]

# Import the runtime eval surface; degrade gracefully if unavailable.
try:
    from runtime.eval import compute_metrics, report, verify_schema, load_slis, export_snapshot
except Exception as exc:  # runtime package or deps missing -> degrade
    print(f"WARN: Agent-Ops eval unavailable ({exc}); showing raw event count only.")
    print(f"==> Agent-Ops: {len(list(events_dir.glob('*.jsonl')))} event file(s) under {events_dir}")
    sys.exit(0)

per_group = load_slis(slis_path) if slis_path else {}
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

# Privacy-safe metrics-only snapshot (aggregate rates/counts, no content).
if export_path:
    payload = export_snapshot(events)
    blob = json.dumps(payload, indent=2, default=str)
    if export_path == "-":
        print("==> Agent-Ops privacy-safe snapshot (metrics only):")
        print(blob)
    else:
        out = Path(export_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(blob + "\n", encoding="utf-8")
        print(f"==> Agent-Ops privacy-safe snapshot written to {export_path} (metrics only)")

if summary_only:
    groups = len(metrics)
    print(f"==> Agent-Ops: {len(events)} event(s) in {groups} backend/profile group(s) (report-only)")
else:
    print(report(metrics, per_group=per_group), end="")
    schema_errors = verify_schema(events)
    if schema_errors:
        print(f"  schema-validity: {len(schema_errors)} violation(s) [WARN] (advisory, not enforced)")
        for err in schema_errors[:10]:
            print(f"    - {err}")
        if len(schema_errors) > 10:
            print(f"    ... and {len(schema_errors) - 10} more")
PY

exit 0
