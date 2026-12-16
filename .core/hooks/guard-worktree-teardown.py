#!/usr/bin/env python3
"""
guard-worktree-teardown.py - PreToolUse hook for the bash tool.

Blocks `git worktree remove` on a bench registered `locked: true` in
bench-registry.yaml (ADR-0045 D5/D12). `.00` and `.01` are always treated as
locked (permanent management-plane / HIL benches, never torn down).

Exit codes:
  0  - allow
  2  - block (JSON body on stdout consumed by the harness)

The hook is non-fatal on errors: malformed input, git failure, or any
unexpected exception is logged to stderr and exits 0 so agent work is never
silently killed by a hook error.
"""

import json
import os
import re
import subprocess
import sys

try:
    import yaml
except Exception:  # noqa: BLE001
    yaml = None

BENCH_REGISTRY_REL = "bench-registry.yaml"
ALWAYS_LOCKED = {".00", ".01"}


def _collection_root() -> str:
    """Return the git collection root; fall back to parent of .core/hooks/."""
    script_dir = os.path.dirname(os.path.realpath(__file__))
    try:
        result = subprocess.run(
            ["git", "-C", script_dir, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return os.path.realpath(result.stdout.strip())
    except Exception as exc:  # noqa: BLE001
        print(f"[guard-worktree-teardown] git rev-parse failed: {exc}", file=sys.stderr)
    return os.path.realpath(os.path.join(script_dir, "..", ".."))


def _load_locked_ids() -> set:
    """Return the set of bench ids locked in bench-registry.yaml."""
    locked = set(ALWAYS_LOCKED)
    if yaml is None:
        return locked
    root = _collection_root()
    try:
        with open(os.path.join(root, BENCH_REGISTRY_REL), encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except Exception as exc:  # noqa: BLE001
        print(f"[guard-worktree-teardown] could not read bench-registry.yaml: {exc}", file=sys.stderr)
        return locked
    for b in data.get("benches", []) or []:
        try:
            if b.get("locked"):
                locked.add(str(b.get("id", "")).strip())
        except Exception:  # noqa: BLE001
            continue
    return locked


def _bench_id_from_path(path) -> str | None:
    """Bench dirs are named <project>.<nn>, e.g. AgenticCore.02 -> .02."""
    base = os.path.basename(os.path.normpath(path))
    m = re.search(r"\.(\d+)$", base)
    return "." + m.group(1) if m else None


def _extract_target(command: str):
    """Return the worktree path argument of `git worktree remove`. None if not a remove."""
    if "worktree" not in command.lower() or "remove" not in command.lower():
        return None
    tokens = command.split()
    for i, tok in enumerate(tokens):
        if tok.lower() == "remove" and i > 0 and tokens[i - 1].lower() == "worktree":
            for nxt in tokens[i + 1:]:
                if not nxt.startswith("-"):
                    return nxt.strip("'\"")
            return None
    return None


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception as exc:  # noqa: BLE001
        print(f"[guard-worktree-teardown] Could not parse stdin JSON: {exc}", file=sys.stderr)
        sys.exit(0)

    tool_input = data.get("tool_input", {})
    if not isinstance(tool_input, dict):
        sys.exit(0)
    command = str(tool_input.get("command") or tool_input.get("cmd") or "")

    target = _extract_target(command)
    if not target:
        sys.exit(0)

    bench_id = _bench_id_from_path(target)
    if not bench_id:
        sys.exit(0)

    locked_ids = _load_locked_ids()
    if bench_id not in locked_ids:
        sys.exit(0)

    block_msg = json.dumps({
        "decision": "block",
        "reason": (
            f"Blocked: {bench_id} is a locked bench and cannot be torn down. "
            f"`git worktree remove` requires explicit HIL authorization in the current "
            f"conversation (ADR-0045 D5/D12). Target: {target}"
        ),
    })
    print(block_msg)
    sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"[guard-worktree-teardown] Unexpected error: {exc}", file=sys.stderr)
        sys.exit(0)
