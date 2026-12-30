"""Regression tests for AC-0047 (.00 provisioning cleanup + upgrade .00 gap).

Static + schema-level guards; the end-to-end adoption/export behavior is
covered by test-adopt-target-handling.sh and test-export-framework-severance.sh.
"""

import re
import unittest

from _path import REPO_ROOT


class Adopt00CleanupTests(unittest.TestCase):
    def test_seed_bench_registry_has_real_01_date_and_no_00_placeholder(self):
        import yaml

        doc = yaml.safe_load((REPO_ROOT / "mddocs" / "scripts" / "seed" / "bench-registry.yaml").read_text(encoding="utf-8"))
        benches = doc.get("benches") or []
        self.assertEqual([b.get("id") for b in benches], [".01"])
        self.assertEqual(benches[0].get("created"), "__EXPORT_DATE__")
        self.assertTrue(benches[0].get("locked"))

    def test_no_agent_doc_instructs_auto_provisioning_00(self):
        files = [
            ".agents/bootstrap/adopter-root-AGENT.md",
            ".agents/lead-engineer.md",
            ".agents/ir/lead-engineer.yaml",
            ".opencode/agents/lead-engineer.md",
            ".codex/agents/lead-engineer.toml",
            "mddocs/scripts/bench-status.sh",
            "mddocs/management/agentic/procedures/session-open-checklist.md",
            "mddocs/management/architecture/system/provision-worker-bench.md",
        ]
        forbidden = [
            "First startup (no `.00` exists)",
            "First-startup auto-provision",
            "provision it yourself",
            "provisions it automatically",
            "provisioned once on first startup",
        ]
        for rel in files:
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            for phrase in forbidden:
                self.assertNotIn(phrase.lower(), text.lower(), f"{rel} still contains {phrase!r}")
        # Positive guidance: agents must not auto-provision .00.
        for rel in (".agents/bootstrap/adopter-root-AGENT.md", ".agents/lead-engineer.md"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8").lower()
            self.assertIn("never auto-provision", text, rel)

    def test_provision_bench_pattern_h_has_backup_and_sha256_journal(self):
        script = (REPO_ROOT / "mddocs" / "scripts" / "provision-bench.sh").read_text(encoding="utf-8")
        for needle in ("overlay-backup", "SHA256SUMS", "sha256_file", "chmod 600", "AGENT.md.orig", "opencode.json.orig"):
            self.assertIn(needle, script)

    def test_adopt_has_step9_provisioning_and_existing_00_guard(self):
        adopt = (REPO_ROOT / "mddocs" / "scripts" / "setup" / "adopt.sh").read_text(encoding="utf-8")
        self.assertIn("Step 9", adopt)
        self.assertIn("provision-bench.sh", adopt)
        self.assertIn("--pattern h", adopt)
        self.assertIn("already exists", adopt)
        self.assertIn("refusing to overwrite", adopt)
        # Step 9 must run after export (repo/initial commit) and after Step 8 adapter.
        step9 = adopt.index('log "==> Step 9: provisioning')
        self.assertLess(adopt.index("Step 4 complete"), step9)
        self.assertLess(adopt.index("Step 8: configuring tool adapter"), step9)

    def test_export_framework_substitutes_export_date_in_seed(self):
        export = (REPO_ROOT / "mddocs" / "scripts" / "export-framework.sh").read_text(encoding="utf-8")
        self.assertIn("__EXPORT_DATE__", export)
        self.assertIn("seed_adopter_state \"$target\" \"$SLUG\" \"$export_date\"", export)

    def test_upgrade_runbook_and_gate_cover_00_preservation_and_hard_stop(self):
        doc = (REPO_ROOT / "mddocs" / "management" / "reference" / "adoption" / "adopter-upgrade.md").read_text(encoding="utf-8")
        doc_flat = re.sub(r"\s+", " ", doc)
        self.assertIn("keep the existing `.01` + `.00` pair intact", doc_flat)
        self.assertIn("never copy customer repos automatically", doc_flat)
        self.assertIn("refresh `.00/AGENT.md` and `.00/opencode.json` in place", doc_flat)
        gate = (REPO_ROOT / "mddocs" / "scripts" / "upgrade-check.sh").read_text(encoding="utf-8")
        self.assertIn("HIL_BENCH_DIR", gate)
        self.assertIn("hil_workspace_present", gate)
        self.assertIn("pair intact for rollback", gate)
        self.assertIn("never copy customer repos into the new .00 automatically", gate)

    def test_adr_0048_present_and_indexed(self):
        adr = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "adr-0048-adoption-hil-workspace-provisioning-upgrade.md").read_text(encoding="utf-8")
        self.assertIn("Adoption-Time HIL Workspace Provisioning and Upgrade Preservation", adr)
        self.assertIn("**Status:** accepted", adr)
        idx = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "index.md").read_text(encoding="utf-8")
        self.assertRegex(idx, r"\[ADR-0048\].*accepted")


if __name__ == "__main__":
    unittest.main()
