"""Regression tests for the worktree-teardown guard (ADR-0045 D5/D12).

The PreToolUse hook blocks `git worktree remove` on a bench registered
`locked: true` in bench-registry.yaml, or on the permanent `.00` / `.01`
benches. It resolves the target to a real worktree path (honoring `git -C` and
`.`), so `git -C ../X.01 worktree remove .` is caught. Non-locked worker benches
and other bash commands are allowed.
"""

import json
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

from _path import REPO_ROOT  # noqa: F401

HOOK = os.path.join(REPO_ROOT, ".core", "hooks", "guard-worktree-teardown.py")

_spec = importlib.util.spec_from_file_location("guard_worktree_teardown", HOOK)
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)


def run_hook(command, workdir=None):
    """Invoke the hook with a bash `command` (+ optional workdir) on stdin."""
    tool_input = {"command": command}
    if workdir:
        tool_input["workdir"] = workdir
    payload = json.dumps({"tool_input": tool_input})
    return subprocess.run([sys.executable, HOOK], input=payload, capture_output=True, text=True)


class GuardWorktreeTeardownTests(unittest.TestCase):
    def test_locked_01_blocked(self):
        res = run_hook("git worktree remove ../AgenticCore.01")
        self.assertEqual(res.returncode, 2)
        self.assertIn("locked", res.stdout)

    def test_locked_00_blocked(self):
        res = run_hook("git worktree remove --force ../AgenticCore.00")
        self.assertEqual(res.returncode, 2)

    def test_logical_dot_via_ctx_blocked(self):
        # `git -C <dir> worktree remove .` resolves the target dir -> '.01'
        res = run_hook("git -C ../AgenticCore.01 worktree remove .")
        self.assertEqual(res.returncode, 2)

    def test_worker_non_locked_allowed(self):
        res = run_hook("git worktree remove ../AgenticCore.02")
        self.assertEqual(res.returncode, 0)

    def test_non_remove_allowed(self):
        res = run_hook("git status")
        self.assertEqual(res.returncode, 0)

    def test_remove_no_path_allowed(self):
        res = run_hook("git worktree remove")
        self.assertEqual(res.returncode, 0)

    def test_registry_locked_worker_via_fixture(self):
        # Proves the registry `id` key (string + float). A `.02` locked:true is
        # blocked; `.03` locked:false is not.
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as f:
            f.write("benches:\n"
                    "  - id: '.02'\n    locked: true\n"
                    "  - id: '.03'\n    locked: false\n")
            path = f.name
        try:
            locked = g._load_locked_ids(path)
            self.assertIn(".02", locked)
            self.assertNotIn(".03", locked)
        finally:
            os.unlink(path)

    def test_norm_bench_id_forms(self):
        self.assertEqual(g._norm_bench_id(".02"), ".02")
        self.assertEqual(g._norm_bench_id(0.02), ".02")
        self.assertEqual(g._norm_bench_id(0.0), ".00")
        self.assertEqual(g._norm_bench_id("0.02"), ".02")


if __name__ == "__main__":
    unittest.main()
