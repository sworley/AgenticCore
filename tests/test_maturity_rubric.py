"""Rubric conformance test (ADR-0037 Decision A).

Fail-closed: every Prompt IR must declare a valid maturity_level + scope, and the
settled role mapping must match. A missing or changed value fails the test, so a
level/scope change requires an explicit ADR update rather than a silent edit.
"""

import unittest
from pathlib import Path

import yaml

from _path import REPO_ROOT  # noqa: F401

VALID_LEVELS = {"L0", "L1", "L2", "L3", "L4"}
VALID_SCOPES = {"program", "project", "routing-planning", "worker"}

# ADR-0037 settled mapping: role -> (maturity_level, scope).
SETTLED_MAPPING = {
    "lead-engineer": ("L3", "program"),
    "baseline-steward": ("L3", "program"),
    "orchestrator": ("L3", "routing-planning"),
    "docs-reviewer": ("L1", "worker"),
    "code-reviewer": ("L1", "worker"),
    "ux-engineer": ("L1", "worker"),
    "security-reviewer": ("L2", "worker"),
    "docs-engineer": ("L2", "worker"),
    "ops-engineer": ("L2", "worker"),
    "ai-engineer": ("L2", "worker"),
    "infra-engineer": ("L2", "worker"),
    "azure-cloud-engineer": ("L2", "worker"),
    "aws-architect": ("L2", "worker"),
    "security-engineer": ("L2", "worker"),
    "release-engineer": ("L2", "worker"),
    "attendant": ("L2", "worker"),
    "hil-assistant": ("L2", "worker"),
}

IR_DIR = REPO_ROOT / ".agents" / "ir"


class MaturityRubricTests(unittest.TestCase):
    def _roles(self):
        return {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in IR_DIR.glob("*.yaml")}

    def test_every_ir_has_valid_level_and_scope(self):
        for role, doc in self._roles().items():
            with self.subTest(role=role):
                self.assertIn(doc.get("maturity_level"), VALID_LEVELS,
                              f"{role} has invalid maturity_level: {doc.get('maturity_level')}")
                self.assertIn(doc.get("scope"), VALID_SCOPES,
                              f"{role} has invalid scope: {doc.get('scope')}")

    def test_settled_mapping_matches(self):
        docs = self._roles()
        self.assertEqual(set(docs.keys()), set(SETTLED_MAPPING.keys()),
                         "role roster and settled-mapping keys differ")
        for role, (level, scope) in SETTLED_MAPPING.items():
            with self.subTest(role=role):
                self.assertEqual(docs[role]["maturity_level"], level)
                self.assertEqual(docs[role]["scope"], scope)

    def test_every_meta_role_has_a_rubric_entry(self):
        meta = yaml.safe_load((REPO_ROOT / ".agents" / "_meta.yaml").read_text(encoding="utf-8"))
        ir_roles = {p.stem for p in IR_DIR.glob("*.yaml")}
        self.assertEqual(set(meta.keys()), ir_roles)


if __name__ == "__main__":
    unittest.main()
