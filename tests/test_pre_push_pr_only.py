"""Regression tests for the pre-push PR-only hook (ADR-0036 / ADR-0004).

The hook blocks a DIRECT push to `refs/heads/dev` or `refs/heads/main`, so those
branches can only be updated via a pull-request merge. Feature branches are
allowed.
"""

import os
import subprocess
import sys
import unittest

from _path import REPO_ROOT  # noqa: F401

HOOK = os.path.join(REPO_ROOT, ".core", "hooks", "pre-push-pr-only.py")


def run_push(remote_refs, argv_refs=None):
    """Invoke the hook. `remote_refs` are supplied on stdin (git pre-push
    protocol); `argv_refs` are supplied as trailing arguments (also supported)."""
    stdin = "".join(f"refs/heads/a {i} {r} {i}\n" for i, r in enumerate(remote_refs))
    cmd = [sys.executable, HOOK, "origin", "git@github.com:example/repo.git"]
    if argv_refs:
        for r in argv_refs:
            cmd += ["refs/heads/a", "aaaa", r, "bbbb"]
    return subprocess.run(cmd, input=stdin, capture_output=True, text=True)


class PrePushPrOnlyTests(unittest.TestCase):
    def test_direct_dev_push_blocked(self):
        res = run_push(["refs/heads/dev"])
        self.assertEqual(res.returncode, 1)
        self.assertIn("BLOCKED", res.stderr)
        self.assertIn("refs/heads/dev", res.stderr)

    def test_direct_main_push_blocked(self):
        res = run_push(["refs/heads/main"])
        self.assertEqual(res.returncode, 1)
        self.assertIn("refs/heads/main", res.stderr)

    def test_feature_branch_allowed(self):
        res = run_push(["refs/heads/feat/AC-0028-x"])
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_mixed_push_with_protected_ref_blocked(self):
        res = run_push(["refs/heads/feat/a", "refs/heads/dev"])
        self.assertEqual(res.returncode, 1)
        self.assertIn("refs/heads/dev", res.stderr)

    def test_argv_refs_also_checked(self):
        res = run_push([], argv_refs=["refs/heads/main"])
        self.assertEqual(res.returncode, 1)
        self.assertIn("refs/heads/main", res.stderr)


if __name__ == "__main__":
    unittest.main()
