---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Delivery
purpose: Running draft of the next release notes
---

# Unreleased - Next Release Notes (running draft)

Running candidate material for the next baseline release. This is the single
source of truth for what will ship. Formal release notes are written to
`mddocs/management/delivery/releases/vX.Y.Z.md` at release time (see
[`mddocs/management/delivery/release-process.md`](../release-process.md)).

**Last release:** `v1.0.0` (2026-11-30).

Candidate material is gathered here across sessions - append `[type] short description`
entries at session close. The next release notes (v1.1.0, a MINOR release) will be seeded at release time.

> **Release classification:** this release is a **MINOR** (`v1.1.0`) per
> [ADR-0039](../../governance/decisions/adr-0039-release-versioning-policy.md) - backward-compatible
> new capability, governance hardening, and internal taxonomy reorg. There is no removed
> public interface, no breaking change without a migration path, and no
> full-reconciliation architecture boundary. The exact version number is confirmed by
> baseline-steward at release Step 1 (G-1).

## Candidate entries (v1.1.0)

- [feature] `aws-architect` subagent (ADR-0041, AC-0019): AWS GovCloud (US)-preferring
  SME - Well-Architected design, DoD SRG impact-level boundary mapping
  (IL2/IL4/IL5/IL6), Zero Trust (NIST SP 800-207) and least-privilege guardrails,
  SRE and DevSecOps. `L2`/`worker`; added to the rubric settled mapping, IR,
  `_meta.yaml`, `model-profile.yaml`, and `profiles.yaml`.
- [feature] Adopter upgrade decision gate (`upgrade-check.sh`, SH-0053) + rewritten
  adopter upgrade runbook (AC-0020). Upgrading now starts with an **ancestry-based**
  gate: a candidate upgrade must share ancestry with the adopter's baseline
  (`merge-base(baseline,target)==baseline`), else it is a hard stop (`RE-EXPORT`).
  Detects adopter-customized files that changed upstream (`RECONCILE`) and
  guardrail/boundary deltas needing a security-review (`UPGRADE_VALIDATE`), and
  enforces the ADR namespace/plane rule. **Adopter impact (Required for upgrade):**
  use `adopter-upgrade.md`; version numbers are identifiers only - ancestry decides.
- [feature] Plane-scoped content privacy (ADR-0042, AC-0021): boundary-based
  identifiers (permitted on the adopter-internal surface for provenance/attribution;
  stripped from the distribution surface) and a `pre-push-sanctioned-remote.py` hook.
  Secrets/credentials/tokens/CUI/classified stay prohibited everywhere.
- [feature] Codex project-scoped agent surface (AC-0022): `.codex/agents/*.toml`
  rendered by `sync-agents.sh` from the canonical `.agents/` source; skills are shared
  (not mirrored) across runtimes; `config.toml`/`README.md` gitignored + export-excluded.
- [feature] MCP architecture (ADR-0040): single-source manifest + portable per-runtime
  wiring; preflight catches codex drift.
- [feature] Reusable skills surface: tool-neutral `.agents/skills/` source root + index;
  guarded opencode/codex launcher wrappers; `ac-release` skill.
- [feature] Adoption-time project migration + clean mdBook navigation (AC-0023/AC-0024):
  `migrate-projects.py` (SH-0055) migrates prior project contexts and repairs
  frontmatter; `nav.yaml` + `generate-summary.py` (SH-0054) render `SUMMARY.md`
  declaratively (`--check` as a 4th validate-docs gate); `ac-nav` +
  `ac-project-context-migration` skills.
- [docs] Taxonomy directory reorg (AC-0025, phase B): consolidate the legacy
  `release-notes/`, `faq/`, `examples/`, `onboarding/`, `backlog.md` into the taxonomy
  homes; legacy locations become `primary: false` + redirect compat stubs.
- [feature] Re-adopt the adoption toolchain as adopter-facing, superseding the
  over-rigid ADR-0032 rejection (ADR-0043, `Supersedes: ADR-0032`). Adds a
  machine-checked `runtime_context` (`framework|adopter`) boundary control in
  `reconcile-metadata-registry.py` (blocking), a development-scope invariant, and a
  guardrail-never-removes-a-legitimate-artifact rule. Restores `mddocs/management/tooling/`
  (scripts, tests, git-hooks guardrail, `python/requirements/` locks +
  `verified-target.json`, `requirements-test.txt`).
- [feature] Two-track CVE scanning (ADR-0043, AC-0026): **track 1** harness-only gate
  (`check-cve.sh`, SH-0056, scans framework `requirements.txt` via `pip-audit`,
  CI `--check`, does not ship) and **track 2** adopter-facing tool
  (`check-cve-adopter.sh`, SH-0057, audits the adopting project's installed `.venv`,
  `runtime_context: adopter`, ships, runs in the adopting repo's CI).
- [routine] ADR-0029 stale "retained subset per ADR-0032" immediate-action corrected via
  supersession in ADR-0043 + supersession-ledger outcome; released ADR-0029 text left
  frozen (ADR-0035 D2) (AC-0026).
- [patch] CI: install pinned `uv==0.13.13` before the harness CVE step and add a
  missing-`uv` guard to `check-cve.sh`/`check-cve-adopter.sh` (runner lacked `uv`).
- [patch] Setup hardening: fail-fast `--profile` validation in `adopt.sh` and
  `tool-adapter.sh`.
