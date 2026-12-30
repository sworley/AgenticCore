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
        self.assertIn("required = true", out)
        self.assertNotIn("required = false", out)

    def test_rag_docs_is_required_in_manifest(self):
        import json

        manifest = json.loads((REPO_ROOT / "mcp" / "manifest.json").read_text(encoding="utf-8"))
        for s in manifest["servers"]:
            self.assertTrue(s.get("required"), f"{s['id']} should be required")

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
            "required = true", 'cwd = "."\nrequired = true', 1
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

    def test_check_servers_passes_for_initialize_handshake(self):
        import json

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            server = td_path / "fake_server.py"
            server.write_text(
                "import json, sys\n"
                "req = json.loads(sys.stdin.readline())\n"
                "print(json.dumps({'jsonrpc':'2.0','id':req.get('id',1),'result':"
                "{'protocolVersion':'2025-06-18','capabilities':{},"
                "'serverInfo':{'name':'fake','version':'0.1'}}}), flush=True)\n",
                encoding="utf-8",
            )
            manifest = td_path / "manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "servers": [
                            {
                                "id": "fake",
                                "command": sys.executable,
                                "args": [str(server)],
                                "required": True,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            check = _run("--manifest", str(manifest), "--check-servers")
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("[ok] fake (fake 0.1)", check.stdout)
            self.assertIn("1 MCP server(s) initialized successfully", check.stdout)

    def test_check_servers_fails_when_server_does_not_initialize(self):
        import json

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            manifest = td_path / "manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "servers": [
                            {
                                "id": "broken",
                                "command": sys.executable,
                                "args": ["-c", "import sys; sys.exit(1)"],
                                "required": True,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            check = _run("--manifest", str(manifest), "--check-servers")
            self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
            self.assertIn("[FAIL] broken", check.stderr + check.stdout)
            self.assertIn("failed initialize handshake", check.stderr + check.stdout)


if __name__ == "__main__":
    unittest.main()
