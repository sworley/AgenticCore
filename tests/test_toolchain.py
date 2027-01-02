"""Regression tests for mddocs/scripts/setup/toolchain.sh.

Covers AC-0045:
- installed versions newer than the manifest pin are accepted as OK
  (semantic/numeric comparison, not exact string equality or lexicographic),
- installed versions older than the pin are flagged for update,
- --install skips newer/equal tools (no downgrade),
- system installers are platform-aware: apt on Linux (never brew), brew on macOS.

The toolchain script is exercised with fake binaries in a temporary PATH so the
results do not depend on the host's installed tools, OS, or package manager.
"""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from _path import REPO_ROOT

SCRIPT = REPO_ROOT / "mddocs" / "scripts" / "setup" / "toolchain.sh"

TOOL_OUTPUT = {
    "git": "git version 2.43.0",
    "mdbook": "mdbook v0.5.4",
    "jq": "jq-1.7.1",
    "python3": "Python 3.12.1",
    "uv": "uv 0.5.0",
    "mdbook-mermaid": "mdbook-mermaid 0.17.1",
    "typos": "typos-cli 1.52.2",
    "gh": "gh 2.50.0",
}


class ToolchainTests(unittest.TestCase):
    def _make_env(self, tmpdir, *, platform="Linux", apt=True, versions=None, missing=()):
        tmp = Path(tmpdir)
        fake_bin = tmp / "fakebin"
        sys_bin = tmp / "sysbin"
        home = tmp / "home"
        cargo_bin = tmp / "cargo"
        for d in (fake_bin, sys_bin, home, cargo_bin):
            d.mkdir(parents=True, exist_ok=True)

        # Minimal coreutils the script needs, shadowed by fake tools below.
        for cmd in ("dirname", "grep", "head", "cat"):
            src = shutil.which(cmd)
            if src:
                (sys_bin / cmd).symlink_to(src)

        def make_exe(name, body):
            path = fake_bin / name
            path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
            path.chmod(0o755)

        make_exe("uname", f"echo {platform}")
        if apt:
            make_exe("apt-get", "exit 0")

        outputs = dict(TOOL_OUTPUT)
        outputs.update(versions or {})
        for name, out in outputs.items():
            if name in missing:
                continue
            make_exe(name, f"echo '{out}'")

        env = {
            "PATH": f"{fake_bin}:{sys_bin}",
            "HOME": str(home),
            "CARGO_BIN": str(cargo_bin),
            "TERM": "dumb",
        }
        return env

    def _run(self, env, *args):
        bash = shutil.which("bash") or "/bin/bash"
        return subprocess.run(
            [bash, str(SCRIPT), *args],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
        )

    def test_newer_installed_versions_are_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            env = self._make_env(
                td,
                versions={
                    "mdbook": "mdbook v0.5.4",
                    "mdbook-mermaid": "mdbook-mermaid 0.17.1",
                    "typos": "typos-cli 1.52.2",
                },
            )
            result = self._run(env, "--check")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            out = result.stdout
            self.assertIn("[ok]   mdbook (installed 0.5.4 >= pinned 0.5.3)", out)
            self.assertIn(
                "[ok]   mdbook-mermaid (installed 0.17.1 >= pinned 0.17.0)", out
            )
            self.assertIn("[ok]   typos (installed 1.52.2 >= pinned 1.48.0)", out)
            self.assertNotIn("[UPDATE]", out)
            self.assertNotIn("[warn]", out)

    def test_version_compare_is_numeric_not_lexical(self):
        with tempfile.TemporaryDirectory() as td:
            env = self._make_env(
                td,
                versions={
                    "mdbook": "mdbook v0.5.10",
                    "typos": "typos-cli 1.100.0",
                },
            )
            result = self._run(env, "--check")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("[ok]   mdbook (installed 0.5.10 >= pinned 0.5.3)", result.stdout)
            self.assertIn("[ok]   typos (installed 1.100.0 >= pinned 1.48.0)", result.stdout)

    def test_older_required_version_is_flagged_for_update(self):
        with tempfile.TemporaryDirectory() as td:
            env = self._make_env(td, versions={"mdbook": "mdbook v0.5.2"})
            result = self._run(env, "--check")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("[UPDATE]  mdbook - installed 0.5.2, pinned 0.5.3", result.stdout)

            dry = self._run(env, "--install", "--dry-run")
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertIn("[install] mdbook 0.5.3", dry.stdout)
            self.assertIn("would run: cargo install mdbook --version 0.5.3", dry.stdout)

    def test_install_skips_newer_tools_without_downgrade(self):
        with tempfile.TemporaryDirectory() as td:
            env = self._make_env(td, versions={"mdbook": "mdbook v0.5.4"})
            result = self._run(env, "--install", "--dry-run")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(
                "[skip] mdbook - installed 0.5.4 >= pinned 0.5.3 (no downgrade)",
                result.stdout,
            )
            self.assertNotIn("[install] mdbook", result.stdout)
            self.assertNotIn("cargo install mdbook --version 0.5.3", result.stdout)

    def test_shellcheck_is_not_managed_or_reported(self):
        with tempfile.TemporaryDirectory() as td:
            env = self._make_env(td, missing=("shellcheck",))
            result = self._run(env, "--check")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("shellcheck", result.stdout)
            self.assertNotIn("shellcheck", result.stderr)

            dry = self._run(env, "--install", "--dry-run")
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertNotIn("shellcheck", dry.stdout)
            self.assertNotIn("shellcheck", dry.stderr)

    def test_linux_system_hints_use_apt_not_brew(self):
        with tempfile.TemporaryDirectory() as td:
            env = self._make_env(td, platform="Linux", apt=True, missing=("shellcheck", "gh"))
            result = self._run(env, "--check")
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            out = result.stdout
            self.assertIn(
                "[optional] gh - missing. Install: sudo apt-get install gh",
                out,
            )
            self.assertNotIn("shellcheck", out)
            self.assertNotIn("brew install", out)

            dry = self._run(env, "--install", "--dry-run")
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertIn("would run: sudo apt-get install gh", dry.stdout)
            self.assertNotIn("shellcheck", dry.stdout)
            self.assertNotIn("brew install", dry.stdout)

    def test_macos_system_hints_use_brew(self):
        with tempfile.TemporaryDirectory() as td:
            env = self._make_env(td, platform="Darwin", apt=False, missing=("shellcheck", "gh"))
            result = self._run(env, "--check")
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn(
                "[optional] gh - missing. Install: brew install gh",
                result.stdout,
            )
            self.assertNotIn("shellcheck", result.stdout)
            self.assertNotIn("apt-get install", result.stdout)


if __name__ == "__main__":
    unittest.main()
