"""Behavioral test for provision-bench.sh Pattern H (AC-0047).

Creates a throwaway .01 repo (sibling .00 is created by the script) and verifies:
- .00 worktree + hil-assistant AGENT.md/AGENTS.md/opencode.json overlay,
- restricted backup copies + SHA256 journal under .bench/overlay-backup/,
- hashes match originals and overlays,
- worktree remains clean (skip-worktree hides overlays; .bench is gitignored).
"""

import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from _path import REPO_ROOT

SCRIPT = REPO_ROOT / "mddocs" / "scripts" / "provision-bench.sh"


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@unittest.skipUnless(
    shutil.which("git") and shutil.which("jq") and (shutil.which("sha256sum") or shutil.which("shasum")),
    "requires git, jq, and sha256sum/shasum",
)
class ProvisionPatternHTests(unittest.TestCase):
    def test_pattern_h_overlay_backup_and_sha256_journal(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "PHTEST.01"
            repo.mkdir()
            (repo / ".agents" / "bootstrap").mkdir(parents=True)
            (repo / ".agents" / "bootstrap" / "bench-AGENT.md.pattern-h").write_text(
                "# Generated header\n# Hil-assistant persona\n", encoding="utf-8"
            )
            (repo / "AGENT.md").write_text("# Original lead-engineer persona\n", encoding="utf-8")
            (repo / "AGENTS.md").write_text("# Original lead-engineer persona\n", encoding="utf-8")
            (repo / "opencode.json").write_text(
                json.dumps({"default_agent": "lead-engineer", "keep": "me"}, indent=2) + "\n",
                encoding="utf-8",
            )
            (repo / ".gitignore").write_text(".bench/\n", encoding="utf-8")

            env = os.environ.copy()
            env.update(
                GIT_AUTHOR_NAME="Test",
                GIT_AUTHOR_EMAIL="test@example.invalid",
                GIT_COMMITTER_NAME="Test",
                GIT_COMMITTER_EMAIL="test@example.invalid",
            )
            subprocess.run(["git", "init", "-q"], cwd=repo, env=env, check=True)
            subprocess.run(["git", "add", "."], cwd=repo, env=env, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, env=env, check=True)

            result = subprocess.run(
                ["sh", str(SCRIPT), "--pattern", "h"],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            bench = base / "PHTEST.00"
            self.assertTrue(bench.is_dir(), result.stdout + result.stderr)
            self.assertIn("Hil-assistant persona", (bench / "AGENT.md").read_text(encoding="utf-8"))
            self.assertNotIn("Generated header", (bench / "AGENT.md").read_text(encoding="utf-8"))
            self.assertEqual((bench / "AGENT.md").read_text(encoding="utf-8"),
                             (bench / "AGENTS.md").read_text(encoding="utf-8"))
            oc = json.loads((bench / "opencode.json").read_text(encoding="utf-8"))
            self.assertEqual(oc["default_agent"], "hil-assistant")
            self.assertEqual(oc["keep"], "me")
            self.assertTrue((bench / ".bench" / "assignment.md").is_file())

            backup_dir = bench / ".bench" / "overlay-backup"
            agent_orig = backup_dir / "AGENT.md.orig"
            agents_orig = backup_dir / "AGENTS.md.orig"
            oc_orig = backup_dir / "opencode.json.orig"
            journal = backup_dir / "SHA256SUMS"
            for p in (agent_orig, agents_orig, oc_orig, journal):
                self.assertTrue(p.is_file(), f"missing {p}")
            self.assertIn("Original lead-engineer persona", agent_orig.read_text(encoding="utf-8"))
            self.assertIn("Original lead-engineer persona", agents_orig.read_text(encoding="utf-8"))
            self.assertEqual(json.loads(oc_orig.read_text(encoding="utf-8"))["default_agent"], "lead-engineer")

            journal_text = journal.read_text(encoding="utf-8")
            self.assertIn(f"{_sha256(agent_orig)}  AGENT.md.orig", journal_text)
            self.assertIn(f"{_sha256(agents_orig)}  AGENTS.md.orig", journal_text)
            self.assertIn(f"{_sha256(bench / 'AGENT.md')}  AGENT.md", journal_text)
            self.assertIn(f"{_sha256(bench / 'AGENTS.md')}  AGENTS.md", journal_text)
            self.assertIn(f"{_sha256(oc_orig)}  opencode.json.orig", journal_text)
            self.assertIn(f"{_sha256(bench / 'opencode.json')}  opencode.json", journal_text)

            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(backup_dir.stat().st_mode), 0o700)
                for p in (agent_orig, agents_orig, oc_orig, journal):
                    self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o600)

            status = subprocess.run(
                ["git", "-C", str(bench), "status", "--short"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            self.assertEqual(status, "", f"worktree not clean after overlay: {status}")


if __name__ == "__main__":
    unittest.main()
