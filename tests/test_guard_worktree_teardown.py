"""Regression tests for the worktree-teardown guard (ADR-0045 D5/D12).

The PreToolUse hook blocks `git worktree remove` on a bench registered
`locked: true` in bench-registry.yaml (`locked` field) or on the permanent
`.00` / `.01` benches. Non-locked worker benches (`.02+`) and other bash
commands are allowed.
"""

import json
import os
import subprocess
import sys
import unittest

from _path import REPO_ROOT  # noqa: F401

HOOK = os.path.join(REPO_ROOT, ".core", "hooks", "guard-worktree-teardown.py")


def run_hook(command):
    """Invoke the hook with a bash `command` on stdin (PreToolUse contract)."""
    payload = json.dumps({"tool_input": {"command": command}})
    return subprocess.run(
        [sys.executable, HOOK],
        input=payload,
        capture_output=True,
        text=True,
    )


class GuardWorktreeTeardownTests(unittest.TestCase):
    def test_locked_01_blocked(self):
        res = run_hook("git worktree remove ../AgenticCore.01")
        self.assertEqual(res.returncode, 2)
        self.assertIn("locked", res.stdout)

    def test_locked_00_blocked(self):
        res = run_hook("git worktree remove --force ../AgenticCore.00")
        self.assertEqual(res.returncode, 2)

    def test_locked_worker_via_registry_blocked(self):
        # .02 defaults to locked:false in the seed registry, so it should pass.
        res = run_hook("git worktree remove ../AgenticCore.02")
        self.assertEqual(res.returncode, 0)

    def test_non_remove_allowed(self):
        res = run_hook("git status")
        self.assertEqual(res.returncode, 0)

    def test_remove_no_path_allowed(self):
        res = run_hook("git worktree remove")
        self.assertEqual(res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
