#!/usr/bin/env python3
"""
guard-worktree-teardown.py - PreToolUse hook for the bash tool.

Blocks `git worktree remove` on a bench registered `locked: true` in
bench-registry.yaml (ADR-0045 D5/D12). `.00` and `.01` are always treated as
locked (permanent management-plane / HIL benches, never torn down).

The guard resolves the target to a real worktree path (honoring `git -C <dir>`
and `.`), derives the bench id from that path, and blocks a locked bench.

Exit codes:
  0  - allow
  2  - block (JSON body on stdout consumed by the harness)

The hook is non-fatal only for errors that are NOT a locked-bench match; if it
cannot prove the target is unlocked it still allows (so agent work is never
silently killed by a hook error) - the authoritative gate remains opencode.json
`"git worktree remove *": "ask"`. It fails closed (blocks) only on a confirmed
locked bench.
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


def _norm_bench_id(value):
    """Normalize a registry id to '.NN'.

    Bench ids are YAML values like ".00" (string) or, if unquoted, parsed as
    floats (0.0, 0.02). Normalize either form to '.NN' for matching.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        # e.g. 0.0 -> .00, 0.02 -> .02
        n = int(round(float(value) * 100))
        return ".%02d" % n
    s = str(value).strip()
    if not s or s in ("-", "null", "none"):
        return None
    if re.fullmatch(r"\.\d+", s):
        return s
    m = re.fullmatch(r"0+\.(\d+)", s)  # float-as-string, e.g. "0.02"
    if m:
        return "." + m.group(1)
    return None


def _load_locked_ids(registry_path=None) -> set:
    """Return the set of bench ids locked in bench-registry.yaml.

    `registry_path` is used by tests to point at a fixture; production uses the
    repo-root bench-registry.yaml.
    """
    locked = set(ALWAYS_LOCKED)
    if yaml is None:
        return locked
    root = _collection_root()
    path = registry_path or os.path.join(root, BENCH_REGISTRY_REL)
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except Exception as exc:  # noqa: BLE001
        print(f"[guard-worktree-teardown] could not read bench-registry.yaml: {exc}", file=sys.stderr)
        return locked
    for b in data.get("benches", []) or []:
        try:
            if not b.get("locked"):
                continue
            raw = b.get("id") if b.get("id") is not None else b.get("path")
            bid = _norm_bench_id(raw)
            if bid:
                locked.add(bid)
        except Exception:  # noqa: BLE001
            continue
    return locked


def _find_ctx_dir(tokens):
    """Return the git context dir from a `-C <dir>` flag, if present."""
    for i, tok in enumerate(tokens):
        if tok == "-C" and i + 1 < len(tokens):
            return tokens[i + 1].strip("'\"")
    return None


def _extract_command(command: str):
    """Return (tokens, target, ctx_dir) for a `git worktree remove` command."""
    tokens = command.split()
    target = None
    for i, tok in enumerate(tokens):
        if tok.lower() == "remove" and i > 0 and tokens[i - 1].lower() == "worktree":
            for nxt in tokens[i + 1:]:
                if not nxt.startswith("-"):
                    target = nxt.strip("'\"")
                    break
            break
    if target is None:
        return tokens, None, _find_ctx_dir(tokens)
    return tokens, target, _find_ctx_dir(tokens)


def _resolve_target(command: str, cwd: str):
    tokens, target, ctx = _extract_command(command)
    if target is None:
        return None
    base = ctx or cwd
    if target == ".":
        return os.path.realpath(base)
    if os.path.isabs(target):
        return os.path.realpath(target)
    return os.path.realpath(os.path.join(base, target))


def _bench_id_from_path(path: str):
    base = os.path.basename(os.path.normpath(path))
    m = re.search(r"\.(\d+)$", base)
    return "." + m.group(1) if m else None


def _sanitize(text: str) -> str:
    """Strip control chars for safe reflection in the block reason."""
    return "".join(ch for ch in text if ch.isprintable() or ch in " \t")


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
    workdir = str(tool_input.get("workdir") or os.getcwd())

    if "worktree" not in command.lower() or "remove" not in command.lower():
        sys.exit(0)

    resolved = _resolve_target(command, workdir)
    if resolved is None:
        sys.exit(0)
    bench_id = _bench_id_from_path(resolved)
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
            f"conversation (ADR-0045 D5/D12). Resolved target: {_sanitize(resolved)}"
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
