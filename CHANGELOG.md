# Changelog

All notable changes to AgenticCore are documented here.
Versioning follows semantic versioning: `MAJOR.MINOR.PATCH` (see
[`mddocs/management/delivery/release-process.md`](mddocs/management/delivery/release-process.md)).
Release history starts with the open-source baseline; see `mddocs/management/delivery/releases/` for
published notes.

## [v2.0.0] - 2027-01-02

Command/workbench/persona authority, documentation authority, and Codex/MCP runtime parity (MAJOR per ADR-0039; full-reconciliation boundary).

- Command/workbench/persona model (ADR-0050 supersedes ADR-0019; ADR-0051): `lead-engineer` canonical, `baseline-steward`/`hil-assistant` personae, `attendant`/Pattern W/POC lifecycle retired; `.01` sole Git/worktree authority; durable bench-branch retention; optional remote.
- Documentation authority order ADRs > synchronized `AGENTICCORE_SPEC.md` > derived docs with same-PR spec-sync gate (ADR-0052); Codex `AGENTS.md`/delegation/skill/adapter parity (ADR-0053).
- Workspace scratch boundary and locked-worktree teardown guard (ADR-0045 supersedes ADR-0001); session-state/working-files contract (ADR-0046); project-context assurance/certification (ADR-0044); portable MCP/Codex manifest wiring (ADR-0047 supersedes ADR-0040); `.00` adoption provisioning and upgrade preservation (ADR-0048); project-plane preserve-import policy (ADR-0049).
- Adoption/migration tooling hardening (AC-0028/AC-0029/AC-0037/AC-0042-AC-0054); MCP dependency pins `mcp 1.30.0` / `fastmcp 3.4.10`; hooks, tests, and spec-sync checks updated.
- See `mddocs/management/delivery/releases/v2.0.0.md` for the full release notes, adopter impact, and migration notes.

## [v1.1.0] - 2026-12-12

Adoption-surface and governance hardening (MINOR per ADR-0039); v1.0.0 architecture untouched.

- `aws-architect` subagent (ADR-0041, AC-0019); adopter upgrade decision gate (`upgrade-check.sh`, AC-0020); Codex project-scoped agent surface (AC-0022); MCP server manifest + runtime wiring (ADR-0040); reusable `.agents/skills/` surface.
- Plane-scoped content privacy (ADR-0042, AC-0021); re-adopt the adoption toolchain + `runtime_context` boundary control (ADR-0043, AC-0026); two-track CVE scanning (SH-0056/SH-0057).
- Adoption-time project migration (`migrate-projects.py`) + declarative mdBook nav (`nav.yaml`/`generate-summary.py`) (AC-0023/AC-0024); taxonomy directory reorg (AC-0025).
- Fixes: CI pinned `uv==0.13.13`; setup `--profile` hardening.
- No breaking change; no full-reconciliation boundary. See `mddocs/management/delivery/releases/v1.1.0.md`.

## [v1.0.0] - 2026-11-30

Provider-agnostic model architecture and the Agentic Operations Framework (first MAJOR release; full-reconciliation boundary per ADR-0039).

- Provider-agnostic, 4-layer model architecture (ADR-0038): thin `runtime/` wire
  adapters, structured Prompt IR, declarative `profiles.yaml`, and a single resolution
  precedence. Tier tokens renamed `strong`/`mid`/`cheap` -> `reasoning`/`general`/
  `mechanical`; adds `openai-fast`/`openai-medium`/`openai-reasoning` (Responses API)
  and `bedrock-claude`; `default_profile: openai-medium`. The legacy
  `.agents/model-profile.yaml` shim is still honored (`apply_legacy_tier_tokens`).
- Agentic Operations Framework (ADR-0037): L0-L4 capability maturity rubric + Agent-Ops
  evaluation surface over the Canonical Event Log; `maturity_level` + `scope` now
  required in every Prompt IR (fail-closed).
- ADR-0039 release versioning policy (semantic-version triggers + ADR numbering rule).
- See `mddocs/management/delivery/releases/v1.0.0.md` for the full release notes.

## [v0.9.0] - 2026-11-29

Adoption-surface and framework hygiene hardening; review-evidence standard.

- Adopt-surface fail-closed hardening: the `allowed_in_adopter_repos` gate extended to
  `management/tooling/`, Python bytecode and framework CI excluded from the exported tree,
  and the framework review-ledger data no longer ships (adopters get empty scaffolding).
- Durable guards: `check-privacy.sh` + CI (deployer-neutral hygiene), the
  OpenCode snapshots-disabled guard (`"snapshots": false`, invariant #11, SH-0047), and the
  blocking metadata-completeness gate in `reconcile-metadata-registry.py` (SH-0028).
- Review evidence + approval standard (STD-0002) and `validate-evidence-bundle.py` (SH-0048):
  links the metadata plane to the review-ledger plane, keyed to a repo-local commit/ref.
- Adopter-upgrade runbook (cross-version re-export + reconcile).
- No breaking change; no adopter-Required migration (MINOR).
- See `mddocs/management/delivery/releases/v0.9.0.md` for the full release notes.

## [v0.8.0] - 2026-11-24

Taxonomy/metadata adoption and the metadata-driven shipping contract.

- Documentation/knowledge taxonomy adoption (AC-0013, ADR-0029-0033) with the
  classification-ID metadata contract and machine-checked conformance.
- `allowed_in_adopter_repos` authoritative, fail-closed shipping gate (AC-0014,
  ADR-0015 D-9); adoption-bootstrap tools no longer ship to adopters (adopter-Required).
- Management tooling adoption (AC-0015); ADR forward-only supersede convention
  (AC-0016, ADR-0035); GitHub branch-protection rulesets (AC-0017, ADR-0036).
- Release hygiene: deployer-neutral placeholders, `.tmp` scratch convention.
- See `mddocs/management/delivery/releases/v0.8.0.md` for the full release notes.

## [v0.7.0] - 2026-11-09

Maintenance/consistency release.

- Completed the `AP` → `AC` namespace migration across docs, bench tooling, and
  ADRs (framework consistency).
- Dependency refresh: `mcp` 1.30.0, `fastmcp` 3.4.10, `fastmcp-slim` 3.4.10.
- Release-process hardening (repository-specific mechanics + operational notes).
- See `mddocs/management/delivery/releases/v0.7.0.md` for the full release notes.

## [v0.6.0] - 2026-11-08

First release under the formalized release/baseline process.

- Adoption toolchain: project-local Python venv (`python-env.sh`), generic toolchain
  manager (`toolchain.sh`), mdBook 0.5.3 standardization, `.envrc` hardening.
- Formalized release process: baseline-steward owner/gate ↔ release-engineer executor
  split; release runbook re-attributed; release scaffolding on the v0.5.0 baseline.
- Docs/governance: `CONTRIBUTING.md` two-ways-to-contribute; onboarding/visual clarity.
- See `mddocs/management/delivery/releases/v0.6.0.md` for the full release notes.

## [v0.5.0] - 2026-11-01

Initial open-source baseline (starting point for the formal release process).

- Established the `.core/` governance and enforcement layer (instruction
  contract, invariants, security/docs policy, hooks, scripts, bootstrap, task queue).
- Canonical agent roster (`.agents/`) with 16 roles, auto-synced via
  `sync-agents.sh` to `.opencode/agents/`.
- ADR governance set carried forward (see `mddocs/adr/`).
- Benchmark/worktree bench model; `tasks.yaml` + `bench-registry.yaml` schemas.
- Sanitized for open-source: no organization, customer, or vendor-specific
  identifiers. Git hosting consolidated to a single generic reference.
