---
document_type: backlog
status: active
lifecycle: active
primary: true
domain: Management
---

# Backlog

This page mirrors the current state of `tasks.yaml` for human-readable review.
The authoritative source is always `tasks.yaml`; this page is maintained by
`.01` Lead-Engineer at session close.

| ID | Title | Status | Priority | Agent | Updated |
|---|---|---|---|---|---|
| AC-0001 | Initialize AgenticCore baseline | merged | P1 | lead-engineer | 2026-11-02 |
| AC-0002 | Formalize framework release & baseline process (leads to v0.6.0) | released | P1 | baseline-steward | 2026-11-08 |
| AC-0003 | Release v0.6.0 | released | P1 | baseline-steward | 2026-11-08 |
| AC-0004 | Align bench tooling task slug to AC-NNNN | released | P2 | ops-engineer | 2026-11-09 |
| AC-0005 | Migrate AP namespace to AC across ADRs and reference docs | released | P2 | baseline-steward | 2026-11-09 |
| AC-0006 | Complete AP to AC namespace migration (bench-status, severance test, comments) | released | P2 | ops-engineer | 2026-11-09 |
| AC-0007 | Dependency update: mcp 1.28.1 -> 1.30.0 | released | P2 | ops-engineer | 2026-11-09 |
| AC-0008 | Dependency update: fastmcp 3.4.2 -> 3.4.10 | released | P2 | ops-engineer | 2026-11-09 |
| AC-0009 | Dependency update: fastmcp-slim 3.4.2 -> 3.4.10 | released | P3 | ops-engineer | 2026-11-09 |
| AC-0010 | Release v0.7.0 | released | P1 | baseline-steward | 2026-11-09 |
| AC-0011 | Seed next release baseline (v0.8.0) | merged | P3 | baseline-steward | 2026-11-24 |
| AC-0012 | HIL submission: adopt documentation and knowledge taxonomy (ADR-0029) | merged | P1 | baseline-steward | 2026-11-12 |
| AC-0013 | Annotate script frontmatter contracts (ADR-0029 D4 implementation) | released | P1 | baseline-steward | 2026-11-18 |
| AC-0014 | Wire allowed_in_adopter_repos to export-framework.sh shipping (bootstrap exclusion) | released | P2 | baseline-steward | 2026-11-18 |
| AC-0015 | Adopt management tooling as canonical reusable tooling home | released | P2 | baseline-steward | 2026-11-24 |
| AC-0016 | ADR evolution convention: forward-only supersede and supersession ledger | released | P2 | baseline-steward | 2026-11-24 |
| AC-0017 | Adopt GitHub branch-protection rulesets for main and dev | released | P2 | baseline-steward | 2026-11-24 |
| AC-0018 | Release v0.8.0 | released | P1 | baseline-steward | 2026-11-24 |
| AC-0019 | Add aws-architect agent (AWS GovCloud SME) | released | P2 | ai-engineer | 2026-12-03 |
| AC-0020 | Simplify adopter upgrade path (upgrade-check decision gate) | released | P2 | lead-engineer | 2026-12-03 |
| AC-0021 | Plane-scoped content privacy (ADR-0042 supersedes ADR-0006) | released | P2 | lead-engineer | 2026-12-03 |
| AC-0022 | Codex project-scoped agent surface (.codex/agents/) | released | P2 | lead-engineer | 2026-12-03 |
| AC-0023 | Adoption-time project migration + clean mdBook navigation | released | P2 | lead-engineer | 2026-12-10 |
| AC-0024 | mdBook nav generator (nav.yaml + generate-summary.py + ac-nav skill) | released | P2 | lead-engineer | 2026-12-10 |
| AC-0025 | Taxonomy directory reorg (phase B) + legacy location consolidation | released | P3 | lead-engineer | 2026-12-10 |
| AC-0026 | Re-adopt the adoption toolchain + runtime-context boundary control (supersede ADR-0032) | released | P2 | baseline-steward | 2026-12-09 |
| AC-0027 | Release v1.1.0 | released | P1 | baseline-steward | 2026-12-12 |
| AC-0028 | Add additive per-file project-context recovery + disposition contract (migrate-projects.py) | released | P2 | lead-engineer | 2026-12-14 |
| AC-0029 | Add project-context assurance/certification contract (verify-before-trust; ADR-0044) | released | P2 | lead-engineer | 2026-12-14 |
| AC-0030 | Harness scratch-space boundary + safe .tmp cleanup + worktree-teardown enforcement | released | P1 | baseline-steward | 2026-12-24 |
| AC-0031 | Reconcile .core session-state working-files contract: machine-local notes + ADR-0045 D10 clarification | released | P2 | baseline-steward | 2026-12-28 |
| AC-0032 | Drop phantom next-release-notes scratch; UNRELEASED.md is the single running release-notes draft | released | P2 | baseline-steward | 2026-12-28 |
| AC-0033 | Clean stale ADR/taxonomy references and README taxonomy guidance (Gap 3) | released | P2 | baseline-steward | 2026-12-28 |
| AC-0034 | Enforce and backfill session-state Decision Ledger blocks (Gap 4) | released | P2 | baseline-steward | 2026-12-28 |
| AC-0035 | Correct worktree location guidance in .core/work/README.md (peer benches; Gap 5) | released | P2 | baseline-steward | 2026-12-28 |
| AC-0036 | Anchor the session-state/working-files contract in ADR-0046 (Gap 6) | released | P2 | baseline-steward | 2026-12-28 |
| AC-0037 | Harden migrate-projects adopt flow: source discovery, coverage preflight, safe frontmatter, merge nav/SUMMARY, destination gates | released | P1 | baseline-steward | 2026-12-29 |
| AC-0038 | Clean up adopt.sh header/help notes and step labels | released | P2 | baseline-steward | 2026-12-29 |
| AC-0039 | Single-PR task finalization: record merged state in the ticket's final PR; remove verify CI row from PR template | released | P2 | baseline-steward | 2026-12-29 |
| AC-0040 | Align profile/model documentation with current behavior (contract tightening) | released | P2 | baseline-steward | 2026-12-29 |
| AC-0041 | Align MCP server dependency pins with mcp 1.30.0 / fastmcp 3.4.10 and confirm explicit stdio | released | P1 | baseline-steward | 2026-12-29 |
| AC-0042 | Fix interactive --target suggestion duplicating the current directory basename (sandbox/sandbox) | released | P2 | baseline-steward | 2026-12-29 |
| AC-0043 | Improve adopt onboarding output UX: suppress intermediate export cold-start, quiet Python install, final next-step block at bottom | released | P2 | baseline-steward | 2026-12-29 |
| AC-0044 | Make ac-project-context-migration the primary post-adopt entry point | released | P2 | baseline-steward | 2026-12-29 |
| AC-0045 | Fix toolchain version comparison, platform-aware installers, and stop managing shellcheck | released | P2 | baseline-steward | 2026-12-29 |
| AC-0046 | Fix Codex MCP wiring (omit explicit server cwd) and exclude machine-local session-state notes from export | released | P1 | baseline-steward | 2026-12-29 |
| AC-0047 | Provision .00 as part of fresh adoption, remove agent auto-provisioning, harden overlays, and close the upgrade .00 gap | released | P1 | baseline-steward | 2026-12-30 |
| AC-0048 | Add Step 9 working-tree cleanup: commit adoption-generated tracked changes in .01 | released | P2 | baseline-steward | 2026-12-30 |
| AC-0049 | Ensure rag-docs MCP starts at adoption: require all manifest servers and preflight initialize handshake | released | P1 | baseline-steward | 2026-12-30 |
| AC-0050 | Add --migrate-projects pass-through to adopt.sh with source validation and confirmation | released | P2 | baseline-steward | 2026-12-30 |
| AC-0051 | Add project-plane preserve import, migration provenance, and scoped reference/gate policy | released | P1 | baseline-steward | 2026-12-30 |
| AC-0052 | Fix --migrate-projects PyYAML failure during adoption | released | P1 | baseline-steward | 2026-12-30 |
| AC-0053 | Expose --migrate-exclude pass-through during adoption and clarify failed-export retry state | released | P1 | baseline-steward | 2026-12-30 |
| AC-0054 | Simplify preserve migration provenance to compact snapshot digests; make per-file hashes opt-in | released | P2 | baseline-steward | 2026-12-31 |
| AC-0055 | Document authority hierarchy, synchronized specification, and command/workbench ADRs | released | P1 | baseline-steward | 2026-12-31 |
| AC-0056 | Align derived docs, quick reference, persona/roster model, and workbench workflows | released | P1 | baseline-steward | 2026-12-31 |
| AC-0057 | Fix Codex agent runtime wiring, delegation/skill protocol, and adapter drift | released | P0 | baseline-steward | 2026-12-31 |
| AC-0058 | Align documentation with current ADRs and durable-item references | released | P1 | baseline-steward | 2026-12-31 |
| AC-0059 | Release v2.0.0 | released | P1 | baseline-steward | 2027-01-02 |

**Open items:** (none)

*Last updated: 2027-01-02 (mirrored from tasks.yaml; AC-0059)*
