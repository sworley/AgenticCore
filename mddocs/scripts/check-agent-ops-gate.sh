#!/usr/bin/env bash
# check-agent-ops-gate.sh - Deterministic Agent-Ops regression gate (ADR-0037).
#
# DIFFERS from check-agent-ops.sh in two ways:
#   1. It runs a COMMITTED, deterministic fixture event log - not live events.
#   2. It FAILS (non-zero) on drift - this is the regression gate for CI, not a
#      report-only SLO check. It does NOT enforce the provisional SLI thresholds
#      (a threshold breach is not a failure here); it only fails when the metrics
#      aggregator, the canonical schema, or the fixture itself drifts from the
#      golden snapshot.
#
# USAGE
#   check-agent-ops-gate.sh [--fixture <path>] [--golden <path>] [--quiet]
#
# ARGUMENTS
#   --fixture <path>  Deterministic fixture event log (default:
#                     tests/fixtures/agent-ops/golden-events.jsonl)
#   --golden  <path>  Expected metrics snapshot (default:
#                     tests/fixtures/agent-ops/golden-metrics.json)
#   --quiet           Suppress the PASS banner (only failures print)
#   -h, --help        Show this help and exit
#
# EXIT CODES
#   0  All fixture metrics match the golden snapshot and the log is schema-valid
#   1  Drift: metric mismatch, schema violation, or unexpected group
set -eu

FIXTURE="tests/fixtures/agent-ops/golden-events.jsonl"
GOLDEN="tests/fixtures/agent-ops/golden-metrics.json"
QUIET=0

usage() {
  cat >&2 << 'EOF'
Usage: check-agent-ops-gate.sh [--fixture <path>] [--golden <path>] [--quiet]

Deterministic Agent-Ops regression gate. Replays a committed fixture event log
and fails on any drift in the metrics aggregator, canonical schema, or fixture.

  --fixture <path>  Fixture event log (default: tests/fixtures/agent-ops/golden-events.jsonl)
  --golden  <path>  Expected metrics snapshot (default: tests/fixtures/agent-ops/golden-metrics.json)
  --quiet           Suppress the PASS banner (only failures print)
  -h, --help        Show this help and exit

Exit 0 = fixture metrics match golden (schema-valid); 1 = drift.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --fixture) FIXTURE="$2"; shift 2 ;;
    --golden) GOLDEN="$2"; shift 2 ;;
    --quiet) QUIET=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; usage; exit 1 ;;
  esac
done

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$REPO_ROOT"

# Resolve relative paths against the repo root.
resolve() { case "$1" in /*) echo "$1" ;; *) echo "$REPO_ROOT/$1" ;; esac; }
FIXTURE_ABS="$(resolve "$FIXTURE")"
GOLDEN_ABS="$(resolve "$GOLDEN")"

python3 - "$FIXTURE_ABS" "$GOLDEN_ABS" "$QUIET" << 'PY'
import json, sys
from pathlib import Path

fixture = Path(sys.argv[1])
golden_path = Path(sys.argv[2])
quiet = sys.argv[3] == "1"

# The gate needs the runtime; unlike check-agent-ops.sh there is no graceful
# degrade here - if the runtime is missing the gate cannot assert drift.
try:
    from runtime.eval import compute_metrics, verify_schema
except Exception as exc:
    print(f"ERROR: Agent-Ops runtime unavailable ({exc}); cannot run the gate.")
    sys.exit(1)

events = []
for line in fixture.open(encoding="utf-8"):
    line = line.strip()
    if line:
        events.append(json.loads(line))

errors = verify_schema(events)
if errors:
    print(f"GATE FAIL: fixture log schema-validity: {len(errors)} violation(s)")
    for err in errors[:20]:
        print(f"  - {err}")
    sys.exit(1)

metrics = compute_metrics(events)
computed = {f"{b}/{p}": m for (b, p), m in metrics.items()}
golden = json.loads(golden_path.read_text(encoding="utf-8"))

problems: list[str] = []
if set(computed) != set(golden):
    problems.append(f"group set drifted: computed={sorted(computed)} golden={sorted(golden)}")
for key, expected in golden.items():
    m = computed.get(key)
    if m is None:
        problems.append(f"missing group {key}")
        continue
    if set(m) != set(expected):
        problems.append(f"group {key}: field set drifted (computed={sorted(m)} golden={sorted(expected)})")
        continue
    for name, value in expected.items():
        if m[name] != value:
            problems.append(f"group {key}: {name} drifted (computed={m[name]!r} golden={value!r})")

if problems:
    if not quiet:
        print("GATE FAIL: deterministic Agent-Ops fixture drift")
        for problem in problems:
            print(f"  - {problem}")
    sys.exit(1)

if not quiet:
    print(f"GATE PASS: {len(events)} event(s), {len(golden)} group(s) match golden "
          f"snapshot (schema-valid)")
sys.exit(0)
PY
