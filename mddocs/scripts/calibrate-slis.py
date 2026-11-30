#!/usr/bin/env python3
"""calibrate-slis.py - propose slis.yaml thresholds from privacy-safe snapshots.

Consumes one or more `check-agent-ops.sh --export` snapshots (JSON) and:

  1. Aggregates the counters per (backend, profile) across all snapshots.
  2. Computes the pooled rates plus the per-snapshot distribution.
  3. Proposes warn/alert thresholds (see runtime.calibrate.propose_slis) and
     emits an `slis.yaml`-style override block you can REVIEW and commit on a
     branch off `dev` (open-source-style contribution - NOT auto-applied).

It never sees raw event content: it only reads the aggregate rates/counts that
`--export` produced.

USAGE
  calibrate-slis.py <snapshot.json ... | --dir <dir>> [--out <path>] [--json]
  calibrate-slis.py --dir ./snapshots --out ./proposed-slis.yaml

  --dir <path>   Directory of *export snapshot JSON files (default: read args)
  --out <path>   Write the proposed slis.yaml block to <path> (default: stdout)
  --json         Also emit the aggregate/distribution summary as JSON
  -h, --help     Show help and exit

Exit 0 on success; 1 on no usable snapshots.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Make the repo root importable so `runtime` resolves regardless of the CWD.
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

try:
    from runtime.calibrate import aggregate, distribution, pooled, propose_slis, render_slis
except Exception as exc:  # pragma: no cover - runtime/deps missing
    print(f"ERROR: runtime.calibrate unavailable ({exc}); cannot run calibration.", file=sys.stderr)
    sys.exit(1)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _collect_snapshots(paths: list[str], directory: str | None) -> list[dict]:
    files: list[Path] = []
    if directory:
        files = sorted(Path(directory).glob("*.json"))
    for p in paths:
        fp = Path(p)
        if fp.is_dir():
            files.extend(sorted(fp.glob("*.json")))
        elif fp.suffix == ".json":
            files.append(fp)
        else:
            print(f"WARN: skipping {p} (not a .json snapshot)", file=sys.stderr)
    return [_load(f) for f in files]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="calibrate-slis.py",
        description="Propose slis.yaml thresholds from privacy-safe export snapshots.",
    )
    parser.add_argument("snapshots", nargs="*", help="export snapshot JSON files/dirs")
    parser.add_argument("--dir", help="directory of *export snapshot JSON files")
    parser.add_argument("--out", help="write the proposed slis.yaml block to this path (default stdout)")
    parser.add_argument("--json", action="store_true", help="also emit aggregate/distribution summary as JSON")
    args = parser.parse_args(argv)

    snapshots = _collect_snapshots(args.snapshots, args.dir)
    if not snapshots:
        print("ERROR: no usable snapshots (pass files or --dir).", file=sys.stderr)
        return 1

    entries = aggregate(snapshots)
    proposed = propose_slis(entries)
    block = render_slis(proposed)

    # Human summary table.
    print("==> Agent-Ops SLI calibration (PROPOSAL - review before committing)")
    for entry in entries:
        rates = pooled(entry)
        dist = distribution(entry)
        print(f"[{entry['backend']} / {entry['profile']}]")
        print(f"  events={entry['events']}  tool_results={entry['tool_results']}  "
              f"verification_evals={entry['verification_evals']}  block_evals={entry['block_evals']}")
        for field, r in rates.items():
            d = dist[field]
            print(f"  {field:34} pooled={r:.3f}  per-snapshot "
                  f"p50={_fmt(d['p50'])} p90={_fmt(d['p90'])} samples={d['samples']}")

    if args.json:
        summary = [
            {**entry, "pooled": pooled(entry), "distribution": distribution(entry)}
            for entry in entries
        ]
        print(json.dumps({"schema_version": 1, "groups": summary}, indent=2, default=str))

    print("\n==> proposed slis.yaml overrides (review; omit a metric to keep the global default)\n")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(block, encoding="utf-8")
        print(f"   written to {args.out}")
    else:
        print(block, end="")
    return 0


def _fmt(v) -> str:
    return f"{v:.3f}" if isinstance(v, (int, float)) else "n/a"


if __name__ == "__main__":
    raise SystemExit(main())
