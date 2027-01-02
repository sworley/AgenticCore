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
        for needle in ("overlay-backup", "SHA256SUMS", "sha256_file", "chmod 600", "AGENT.md.orig", "AGENTS.md.orig", "opencode.json.orig"):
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

    def test_adopt_step9_cleanup_commits_managed_paths_only(self):
        adopt = (REPO_ROOT / "mddocs" / "scripts" / "setup" / "adopt.sh").read_text(encoding="utf-8")
        self.assertIn("git -C \"$TARGET\" add -u --", adopt)
        self.assertIn("chore: register .00 HIL workspace and finalize adopter setup", adopt)
        for path in ("bench-registry.yaml", "start-opencode.sh", "start-codex.sh", ".opencode/agents", ".codex/agents", "AGENT.md", "AGENTS.md"):
            self.assertIn(path, adopt)
        self.assertNotIn("git -C \"$TARGET\" add -A", adopt)
        self.assertNotIn("git add -A", adopt)
        self.assertIn("untracked/customer files", adopt)

    def test_export_framework_substitutes_export_date_in_seed(self):
        export = (REPO_ROOT / "mddocs" / "scripts" / "export-framework.sh").read_text(encoding="utf-8")
        self.assertIn("__EXPORT_DATE__", export)
        self.assertIn("seed_adopter_state \"$target\" \"$SLUG\" \"$export_date\"", export)

    def test_upgrade_runbook_and_gate_cover_00_preservation_and_hard_stop(self):
        doc = (REPO_ROOT / "mddocs" / "management" / "reference" / "adoption" / "adopter-upgrade.md").read_text(encoding="utf-8")
        doc_flat = re.sub(r"\s+", " ", doc)
        self.assertIn("keep the existing `.01` + `.00` pair intact", doc_flat)
        self.assertIn("never copy customer repos automatically", doc_flat)
        self.assertIn("refresh `.00/AGENT.md`, `.00/AGENTS.md`, and `.00/opencode.json` in place", doc_flat)
        gate = (REPO_ROOT / "mddocs" / "scripts" / "upgrade-check.sh").read_text(encoding="utf-8")
        self.assertIn("HIL_BENCH_DIR", gate)
        self.assertIn("hil_workspace_present", gate)
        self.assertIn("pair intact for rollback", gate)
        self.assertIn("never copy customer repos into the new .00 automatically", gate)

    def test_adopt_preflights_all_manifest_mcp_servers(self):
        adopt = (REPO_ROOT / "mddocs" / "scripts" / "setup" / "adopt.sh").read_text(encoding="utf-8")
        self.assertIn("--check-servers", adopt)
        # Must run during validation (before Step 8 adapter) and before Step 9.
        mcp_check = adopt.index("--check-servers")
        self.assertLess(adopt.index("Step 7: validating exported target"), mcp_check)
        self.assertLess(mcp_check, adopt.index("Step 8: configuring tool adapter"))
        self.assertLess(mcp_check, adopt.index('log "==> Step 9: provisioning'))
        import json
        manifest = json.loads((REPO_ROOT / "mcp" / "manifest.json").read_text(encoding="utf-8"))
        for s in manifest["servers"]:
            self.assertTrue(s.get("required"), f"{s['id']} must be required")
        adr47 = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "adr-0047-mcp-manifest-portable-codex-wiring.md").read_text(encoding="utf-8")
        self.assertIn("--check-servers", adr47)
        self.assertIn("**Revised:**", adr47)

    def test_adopt_migrate_projects_passthrough_validation_and_confirmation(self):
        adopt = (REPO_ROOT / "mddocs" / "scripts" / "setup" / "adopt.sh").read_text(encoding="utf-8")
        self.assertIn("--migrate-projects", adopt)
        self.assertIn('MIGRATE_PROJECTS=""', adopt)
        self.assertIn('EXPORT_ARGS+=(--migrate-projects "$MIGRATE_PROJECTS")', adopt)
        self.assertIn("source is not a valid prior harness", adopt)
        self.assertIn("cannot be combined with --regen", adopt)
        self.assertIn("cannot combine with --flow rehome", adopt)
        self.assertIn("Migrate projects:", adopt)
        self.assertIn("target is an existing git repo", adopt)
        self.assertIn("would migrate project contexts", (REPO_ROOT / "mddocs" / "scripts" / "export-framework.sh").read_text(encoding="utf-8"))
        skill = (REPO_ROOT / ".agents" / "skills" / "ac-project-context-migration" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("--migrate-projects", skill)

    def test_migrate_exclude_pass_through_and_partial_target_guidance(self):
        adopt = (REPO_ROOT / "mddocs" / "scripts" / "setup" / "adopt.sh").read_text(encoding="utf-8")
        self.assertIn("--migrate-exclude", adopt)
        self.assertIn("MIGRATE_EXCLUDES=()", adopt)
        self.assertIn("--migrate-exclude \"$_mig_exclude\"", adopt)
        self.assertIn("--migrate-exclude requires --migrate-projects", adopt)
        self.assertIn("Migrate excludes:", adopt)
        export = (REPO_ROOT / "mddocs" / "scripts" / "export-framework.sh").read_text(encoding="utf-8")
        self.assertIn("--migrate-exclude", export)
        self.assertIn("MIGRATE_EXCLUDES=()", export)
        self.assertIn("migration_args+=(--exclude \"$mig_exclude\")", export)
        self.assertIn("partially created at: $target", export)
        docs = (REPO_ROOT / "mddocs" / "scripts" / "setup" / "adopt.md").read_text(encoding="utf-8")
        self.assertIn("--migrate-exclude", docs)

    def test_preserve_import_policy_gate_scope_and_adr_0049(self):
        migrate = (REPO_ROOT / "mddocs" / "scripts" / "migrate-projects.py").read_text(encoding="utf-8")
        for needle in ("--mode preserve", "migration-manifest.yaml", "migration.manifest.yaml",
                       "BLOCKING_CATEGORIES", "_check_preserved_markdown",
                       "--relink-mddocs", "--record-file-hashes"):
            self.assertIn(needle, migrate)
        export = (REPO_ROOT / "mddocs" / "scripts" / "export-framework.sh").read_text(encoding="utf-8")
        self.assertIn("--mode preserve --yes", export)
        self.assertIn("ensure_target_python_for_migration", export)
        self.assertIn('"$target/.venv/bin/python"', export)
        self.assertIn("python-env.sh", export)
        self.assertNotIn('python3 "$target/mddocs/scripts/migrate-projects.py"', export)
        links = (REPO_ROOT / "mddocs" / "scripts" / "check-links.sh").read_text(encoding="utf-8")
        self.assertIn("--exclude-project-contexts", links)
        self.assertIn("mddocs/projects/*", links)
        validate = (REPO_ROOT / "mddocs" / "scripts" / "validate-docs.sh").read_text(encoding="utf-8")
        self.assertIn("--exclude-project-contexts", validate)
        privacy = (REPO_ROOT / "mddocs" / "scripts" / "check-privacy.sh").read_text(encoding="utf-8")
        self.assertIn("mddocs/projects/*", privacy)
        reconcile = (REPO_ROOT / "mddocs" / "scripts" / "reconcile-metadata-registry.py").read_text(encoding="utf-8")
        self.assertIn("is_project_context_path", reconcile)
        adr = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "adr-0049-project-plane-preserve-import-and-reference-policy.md").read_text(encoding="utf-8")
        for needle in ("Preserve Import", "**Status:** accepted", "migration-manifest.yaml",
                       "outside `mddocs/`", "secrets, credentials, tokens"):
            self.assertIn(needle, adr)
        idx = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "index.md").read_text(encoding="utf-8")
        self.assertRegex(idx, r"\[ADR-0049\].*accepted")
        skill = (REPO_ROOT / ".agents" / "skills" / "ac-project-context-migration" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("--mode preserve", skill)
        self.assertIn("migration-manifest.yaml", skill)

    def test_adr_0048_present_and_indexed(self):
        adr = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "adr-0048-adoption-hil-workspace-provisioning-upgrade.md").read_text(encoding="utf-8")
        self.assertIn("Adoption-Time HIL Workspace Provisioning and Upgrade Preservation", adr)
        self.assertIn("**Status:** accepted", adr)
        self.assertIn("**Revised:**", adr)
        self.assertIn("git add -u", adr)
        idx = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "index.md").read_text(encoding="utf-8")
        self.assertRegex(idx, r"\[ADR-0048\].*accepted")


if __name__ == "__main__":
    unittest.main()
