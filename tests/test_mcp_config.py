"""Regression tests for MCP manifest runtime config generation (AC-0046)."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _path import REPO_ROOT

SCRIPT = REPO_ROOT / "mcp" / "mcp-config.py"


def _run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )


class McpConfigCodexTests(unittest.TestCase):
    def test_codex_generation_omits_explicit_server_cwd(self):
        result = _run("--codex")
        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertNotIn("cwd =", out)
        for sid in ("rag-docs", "review-ledger-security", "review-ledger-reviews"):
            self.assertIn(f"[mcp_servers.{sid}]", out)
        self.assertIn('command = "uv"', out)
        self.assertIn('args = ["run", ', out)

    def test_check_codex_accepts_generated_config(self):
        generated = _run("--codex")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "config.toml"
            path.write_text(generated.stdout, encoding="utf-8")
            check = _run("--check-codex", str(path))
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("matches", check.stdout)

    def test_check_codex_rejects_explicit_cwd(self):
        generated = _run("--codex")
        broken = generated.stdout.replace(
            "required = false", 'cwd = "."\nrequired = false', 1
        )
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "config.toml"
            path.write_text(broken, encoding="utf-8")
            check = _run("--check-codex", str(path))
            self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
            self.assertIn("explicit cwd", check.stdout)

    def test_check_codex_rejects_absolute_path(self):
        generated = _run("--codex")
        broken = generated.stdout.replace(
            '"mddocs/mcp/mcp-rag-docs/server.py"',
            '"/abs/path/mcp-rag-docs/server.py"',
            1,
        )
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "config.toml"
            path.write_text(broken, encoding="utf-8")
            check = _run("--check-codex", str(path))
            self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
            self.assertIn("absolute path", check.stdout)

    def test_opencode_config_matches_manifest(self):
        check = _run("--check-opencode", "opencode.json")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)


if __name__ == "__main__":
    unittest.main()
