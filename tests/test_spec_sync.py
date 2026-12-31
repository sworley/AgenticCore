"""Static synchronization guards for ADRs, SPEC, derived docs, and Codex wiring."""

import subprocess
import sys
import unittest
from pathlib import Path

from _path import REPO_ROOT


class SpecSyncTests(unittest.TestCase):
    def test_spec_authority_and_required_model(self):
        spec = (REPO_ROOT / "mddocs" / "AGENTICCORE_SPEC.md").read_text(encoding="utf-8")
        spec_flat = " ".join(spec.split())
        # Authority hierarchy: ADRs -> spec -> derived docs.
        self.assertIn("ADRs are the collective decision authority", spec_flat)
        self.assertIn("synchronized normative reference derived from", spec_flat)
        self.assertIn("all other documentation is derived from this specification", spec_flat)
        # Command / bench / persona / workflow model.
        for needle in (
            "`.01` Lead-Engineer",
            "top agent under the HIL",
            "`lead-engineer` is the canonical lead agent role at every bench",
            "`attendant` is retired",
            "Every bench is provisioned as a complete team",
            "Only `.01` Lead-Engineer scales out benches",
            "POC, COA, R&D, operational, and delivery work are ordinary task types",
            "Local Git is initialized at adoption and `main` is the local authoritative",
            "A remote is optional",
            "ADR-0050",
            "ADR-0051",
            "ADR-0052",
            "ADR-0053",
        ):
            self.assertIn(needle, spec_flat)
        # No stale v0.4 placeholder claims.
        for stale in ("PLACEHOLDER - adapter deferred", "TO BE DEFINED - adapter",
                      ".codex/agents/` is marked `PLACEHOLDER", "Version:** v0.4"):
            self.assertNotIn(stale, spec)
        self.assertNotIn("**Status:** Draft", spec)

    def test_adr_supersession_and_ledger(self):
        old = (REPO_ROOT / "mddocs" / "adr" / "adr-0019-role-hierarchy-persona-convention-security-audit-contract.md").read_text(encoding="utf-8")
        self.assertIn("**Status:** superseded", old)
        self.assertIn("**Superseded by:** ADR-0050", old)
        new = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "adr-0050-harness-command-structure-workbench-authority.md").read_text(encoding="utf-8")
        self.assertIn("**Supersedes:** ADR-0019", new)
        self.assertIn("**Status:** accepted", new)
        ledger = (REPO_ROOT / "mddocs" / "management" / "governance" / "decisions" / "supersession-ledger.yaml").read_text(encoding="utf-8")
        self.assertIn("superseded: ADR-0019", ledger)
        self.assertIn("superseding: ADR-0050", ledger)

    def test_agents_md_is_synchronized_codex_instruction_surface(self):
        agent_md = (REPO_ROOT / "AGENT.md").read_text(encoding="utf-8")
        agents_md = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(agent_md, agents_md)
        for needle in ("Command, Delegation, and Skill Protocol",
                       "Delegate before task work", "Skill-first",
                       "lead-engineer",
                       "mddocs/AGENTICCORE_SPEC.md"):
            self.assertIn(needle, agents_md)
        adopter = (REPO_ROOT / ".agents" / "bootstrap" / "adopter-root-AGENT.md").read_text(encoding="utf-8")
        for needle in ("Command, Delegation, and Skill Protocol", "Delegate before task work",
                       "Skill-first", "hil-assistant", "lead-engineer"):
            self.assertIn(needle, adopter)

    def test_codex_adapter_regenerates_agents_and_enables_subagents(self):
        tool_adapter = (REPO_ROOT / "mddocs" / "scripts" / "setup" / "tool-adapter.sh").read_text(encoding="utf-8")
        codex_block = tool_adapter.split("  codex)", 1)[1]
        self.assertIn("bash \"$SYNC\"", codex_block)
        self.assertIn("AGENTS.md", codex_block)
        lead_codex = (REPO_ROOT / ".codex" / "agents" / "lead-engineer.toml").read_text(encoding="utf-8")
        for needle in ("Delegation is required before task work", "Skill-first", "docs-engineer"):
            self.assertIn(needle, lead_codex)
        out = subprocess.run(
            [sys.executable, str(REPO_ROOT / "mcp" / "mcp-config.py"), "--codex"],
            cwd=str(REPO_ROOT), capture_output=True, text=True,
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("[agents]", out.stdout)
        self.assertIn("enabled = true", out.stdout)
        self.assertIn("max_concurrent_threads_per_session", out.stdout)

    def test_derived_docs_have_no_stale_authority_or_poc_lifecycle_conflicts(self):
        core = (REPO_ROOT / ".core" / "agents" / "_context.md").read_text(encoding="utf-8")
        self.assertIn("ADRs = decision authority", core)
        self.assertIn("hil-assistant", core)
        self.assertIn("lead-engineer` is the canonical lead agent role", core)
        self.assertNotIn("opencode-first", core)
        self.assertNotIn("never assign agent tasks here", core)
        process = (REPO_ROOT / "PROCESS.md").read_text(encoding="utf-8")
        self.assertNotIn("## 6. POC Lifecycle", process)
        self.assertIn("Workbench Branch Retention and Reconciliation", process)
        self.assertIn("Only `.01` provisions/scales benches", process)
        poc = (REPO_ROOT / "_poc" / "README.md").read_text(encoding="utf-8")
        self.assertIn("no separate `_poc/` lifecycle", poc)
        spec_links = [
            "management/governance/decisions/adr-0050-harness-command-structure-workbench-authority.md",
            "management/governance/decisions/adr-0051-workbench-provisioning-branch-retention-git-reconciliation.md",
            "management/governance/decisions/adr-0052-documentation-authority-specification-sync.md",
            "management/governance/decisions/adr-0053-codex-agent-runtime-wiring-parity.md",
        ]
        for rel in spec_links:
            self.assertTrue((REPO_ROOT / "mddocs" / rel).is_file(), rel)


if __name__ == "__main__":
    unittest.main()
