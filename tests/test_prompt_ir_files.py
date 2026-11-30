"""Every Prompt IR file under .agents/ir/ must be valid against the schema,
and every role in .agents/_meta.yaml must have a corresponding IR file."""

import glob
import unittest
from pathlib import Path

import yaml

from _path import REPO_ROOT  # noqa: F401

from runtime.prompt_ir import load_ir, validate_ir


class PromptIrFileTests(unittest.TestCase):
    def test_every_ir_file_is_schema_valid(self):
        files = sorted(glob.glob(str(REPO_ROOT / ".agents" / "ir" / "*.yaml")))
        self.assertGreater(len(files), 0, "no .agents/ir/*.yaml files found")
        for f in files:
            with self.subTest(file=f):
                doc = yaml.safe_load(Path(f).read_text(encoding="utf-8")) or {}
                errors = validate_ir(doc)
                self.assertEqual(errors, [], f"{f} failed Prompt IR validation")

    def test_every_ir_file_loads(self):
        for f in sorted(glob.glob(str(REPO_ROOT / ".agents" / "ir" / "*.yaml"))):
            with self.subTest(file=f):
                load_ir(Path(f))

    def test_every_meta_role_has_an_ir_file(self):
        meta = yaml.safe_load((REPO_ROOT / ".agents" / "_meta.yaml").read_text(encoding="utf-8"))
        roles = set(meta.keys())
        ir_roles = {p.stem for p in (REPO_ROOT / ".agents" / "ir").glob("*.yaml")}
        missing = roles - ir_roles
        self.assertEqual(missing, set(), f"roles missing a Prompt IR: {missing}")


if __name__ == "__main__":
    unittest.main()
