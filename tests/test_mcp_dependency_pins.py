"""Regression tests for MCP server dependency pins and stdio transport (AC-0041)."""

import re
import unittest

from _path import REPO_ROOT


def _requirements():
    pins = {}
    for line in (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==([^\s#]+)", line.strip())
        if m:
            pins[m.group(1).lower()] = m.group(2)
    return pins


def _pep723_dependencies(path):
    text = path.read_text(encoding="utf-8")
    m = re.search(r"# /// script\n(.*?)\n# ///", text, re.S)
    if not m:
        return {}
    deps = {}
    for name, version in re.findall(r'"([A-Za-z0-9_.-]+)==([^"]+)"', m.group(1)):
        deps[name.lower()] = version
    return deps


class McpDependencyPinTests(unittest.TestCase):
    def setUp(self):
        self.pins = _requirements()

    def test_review_ledger_pep723_matches_requirements(self):
        deps = _pep723_dependencies(REPO_ROOT / "mcp" / "review-ledger" / "server.py")
        self.assertEqual(deps.get("mcp"), self.pins.get("mcp"))
        self.assertEqual(deps.get("pyyaml"), self.pins.get("pyyaml"))

    def test_review_ledger_pyproject_matches_requirements(self):
        text = (REPO_ROOT / "mcp" / "review-ledger" / "pyproject.toml").read_text(encoding="utf-8")
        deps = {k.lower(): v for k, v in re.findall(r'"([A-Za-z0-9_.-]+)==([^"]+)"', text)}
        self.assertEqual(deps.get("mcp"), self.pins.get("mcp"))
        self.assertEqual(deps.get("pyyaml"), self.pins.get("pyyaml"))

    def test_rag_docs_pep723_matches_requirements(self):
        deps = _pep723_dependencies(REPO_ROOT / "mddocs" / "mcp" / "mcp-rag-docs" / "server.py")
        self.assertEqual(deps.get("fastmcp"), self.pins.get("fastmcp"))

    def test_mcp_smoke_test_pep723_matches_requirements(self):
        deps = _pep723_dependencies(
            REPO_ROOT / "mddocs" / "scripts" / "mcp-tests" / "test-mcp-rag-docs.py"
        )
        self.assertEqual(deps.get("fastmcp"), self.pins.get("fastmcp"))

    def test_mcp_servers_are_explicit_stdio(self):
        review = (REPO_ROOT / "mcp" / "review-ledger" / "server.py").read_text(encoding="utf-8")
        rag = (REPO_ROOT / "mddocs" / "mcp" / "mcp-rag-docs" / "server.py").read_text(encoding="utf-8")
        self.assertIn('mcp.run(transport="stdio")', review)
        self.assertIn('mcp.run(transport="stdio")', rag)


if __name__ == "__main__":
    unittest.main()
