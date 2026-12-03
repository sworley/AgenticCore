# Summary

[Introduction](index.md)

---

# Getting Started

- [AgenticCore Specification](AGENTICCORE_SPEC.md)
- [Configuration Reference](configuration.md)

---

# Onboarding

- [Visual Overview](onboarding/visual-overview.md)
- [Agent Roster](management/agentic/roster/agent-roster.md)
- [Getting Started](onboarding/getting-started.md)
- [Repository Structure](onboarding/repository-structure.md)
- [Agentic Workflow Overview](management/architecture/workflow/agentic-workflow-overview.md)
- [Bench Model](management/architecture/bench/bench-model.md)
- [Agent Capability Maturity Rubric](management/architecture/agent-maturity-rubric.md)
- [Agent-Ops Surface (runbook)](management/architecture/agent-ops-surface.md)
- [Agent-Ops for Adopters (runbook)](reference.architecture/agent-ops-adopter.md)

---

# Architecture Decisions

- [ADR Index (active)](management/governance/decisions/index.md)
  - [ADR-0029: Documentation and Knowledge Taxonomy Adoption](management/governance/decisions/adr-0029-documentation-taxonomy-adoption.md)
  - [ADR-0030: Forward-Only ADR Adoption and Historical Coexistence](management/governance/decisions/adr-0030-adr-forward-only-coexistence.md)
  - [ADR-0031: Project Contexts and CTX Identifiers](management/governance/decisions/adr-0031-project-contexts-ctx-identifiers.md)
  - [ADR-0032: Classification Metadata and Standard ID Contracts](management/governance/decisions/adr-0032-classification-metadata-id-contracts.md)
  - [ADR-0033: Project Context Adoption / Q5 Seeding](management/governance/decisions/adr-0033-project-context-adoption-q5-seeding.md)
  - [ADR-0034: allowed_in_adopter_repos as the Authoritative Shipping Gate](management/governance/decisions/adr-0034-allowed-in-adopter-repos-authoritative.md)
  - [ADR-0035: ADR Evolution - Forward-Only Supersede and Historical Coexistence](management/governance/decisions/adr-0035-adr-evolution-forward-only-supersede.md)
  - [ADR-0036: GitHub Branch-Protection Rulesets](management/governance/decisions/adr-0036-github-branch-protection-rulesets.md)
  - [ADR-0037: Agentic Operations Framework - Capability Maturity Rubric and Agent-Ops Evaluation Surface](management/governance/decisions/adr-0037-agentic-operations-framework.md)
  - [ADR-0038: Provider-Agnostic Model Profiles and Thin Wire-Adapter Architecture](management/governance/decisions/adr-0038-provider-agnostic-model-profiles.md)
  - [ADR-0039: Release Versioning Policy - Semantic Version Triggers and ADR Numbering](management/governance/decisions/adr-0039-release-versioning-policy.md)
  - [ADR-0040: MCP Server Manifest and Per-Runtime Wiring](management/governance/decisions/adr-0040-mcp-server-manifest-runtime-wiring.md)
  - [ADR-0041: AWS-Architect Role in the Agentic Operations Framework](management/governance/decisions/adr-0041-aws-architect-role.md)
  - [ADR-0042: Plane Separation and Trust-Boundary Content Privacy](management/governance/decisions/adr-0042-plane-separation-trust-boundary-content-privacy.md)
- [ADR Index (historical)](adr/index.md)
  - [ADR-0000: Template](adr/adr-0000-template.md)
  - [ADR-0001: Bootstrap Architecture](adr/adr-0001-bootstrap-architecture.md)
  - [ADR-0002: mcp-rag-docs](adr/adr-0002-mcp-rag-docs.md)
  - [ADR-0003: stdio MCP Architecture](adr/adr-0003-mcp-stdio-architecture.md)
  - [ADR-0004: main Branch Protection](adr/adr-0004-main-branch-protection.md)
  - [ADR-0005: Prompt Traceability and Session Logging](adr/adr-0005-prompt-traceability-session-logging.md)
  - [ADR-0006: External Content Gate Scope](adr/adr-0006-external-content-gate-scope.md)
  - [ADR-0007: Bench Scope Isolation](adr/adr-0007-bench-scope-isolation.md)
  - [ADR-0008: Orchestrator Subagent Routing Layer](adr/adr-0008-orchestrator-subagent-routing-layer.md)
  - [ADR-0009: Agent Portability Model](adr/adr-0009-agent-portability-model.md)
  - [ADR-0010: Hook Rollback Strategy](adr/adr-0010-hook-rollback-strategy.md)
  - [ADR-0011: Lead-Engineer Identity Anchoring](adr/adr-0011-lead-engineer-identity-anchoring.md)
  - [ADR-0012: Bench Assignment - Canonical/Generated Split](adr/adr-0012-bench-assignment-canonical-generated-split.md)
  - [ADR-0013: Pattern A - Two-Flavor Model](adr/adr-0013-pattern-a-two-flavor-model.md)
  - [ADR-0014: Project Task Slug and ADR Ticket Governance](adr/adr-0014-project-slug-adr-ticket-governance.md)
  - [ADR-0015: Framework Distribution and Adoption Model](adr/adr-0015-framework-distribution-adoption-model.md)
  - [ADR-0016: Agentic Toolchain Secret Management](adr/adr-0016-agentic-toolchain-secret-management.md)
  - [ADR-0017: Outer Dependencies and Portable Configuration](adr/adr-0017-outer-dependencies-and-portability.md)
  - [ADR-0018: Credential Injection Pattern](adr/adr-0018-credential-injection-pattern.md)
  - [ADR-0019: Role Hierarchy, Persona Convention, and Delegation Autonomy Boundary](adr/adr-0019-role-hierarchy-persona-convention-security-audit-contract.md)
  - [ADR-0020: Default Model Selection for opencode Sessions](adr/adr-0020-default-model-selection.md)
  - [ADR-0021: Per-Agent Model Tiering (Opt-In Overrides on Top of the Default)](adr/adr-0021-per-agent-model-tiering.md)
  - [ADR-0022: Git-Native Pre-Commit Permission-Order Check and Install-Only Hook Installer](adr/adr-0022-git-pre-commit-permission-order-check.md)
  - [ADR-0023: Config-Enforced opencode MCP Tool Restriction for approve_finding_update](adr/adr-0023-opencode-mcp-tool-restriction.md)
  - [ADR-0024: Informed HIL Override - Documented Risk-Acceptance Valve](adr/adr-0024-informed-hil-override.md)
  - [ADR-0025: Framework Write-Protection Model](adr/adr-0025-framework-write-protection-model.md)
  - [ADR-0026: Release-Branch Curation Model](adr/adr-0026-release-branch-curation-model.md)
  - [ADR-0027: Authoring-Agent Execution Model](adr/adr-0027-authoring-agent-execution-model.md)
  - [ADR-0028: Customer/Project Plane Provisioning](adr/adr-0028-customer-plane-provisioning.md)

---

# Documentation Planes

- [Management Plane](management/index.md)
  - [Architecture](management/architecture/README.md)
  - [Architecture · System](management/architecture/system/AgenticCore-Spec.md)
  - [Agentic](management/agentic/README.md)
  - [Agentic Procedures](management/agentic/procedures/README.md)
  - [Delivery](management/delivery/README.md)
  - [Assurance · Reviews](management/assurance/reviews/ledger-runbook/index.md)
  - [Audits](management/audits/README.md)
  - [Audits · Evidence](management/audits/evidence/README.md)
  - [Governance · Exceptions](management/governance/exceptions/README.md)
  - [Governance · Exceptions · Waiver-Log Contract](management/governance/exceptions/waiver-log-contract.md)
  - [Security · Guardrails](management/security/guardrails/credential-identity/index.md)
  - [Security · Guardrails · Secret](management/security/guardrails/secret-management/index.md)
  - [Tooling](management/tooling/README.md)
- [Projects Plane](projects/index.md)

---

# Reference Architecture

- [Reference Index](reference.architecture/index.md)
  - [Session Open Checklist](reference.architecture/session-open-checklist.md)
  - [Session Close Checklist](reference.architecture/session-close-checklist.md)
  - [Provision Worker Bench](reference.architecture/provision-worker-bench.md)
  - [Bootstrap New Project](reference.architecture/bootstrap-new-project.md)
  - [Adopt a Project Context](reference.architecture/adopt-project-context.md)
  - [Tooling Contract](reference.architecture/tooling-contract.md)
  - [Task Queue Operations](reference.architecture/task-queue-operations.md)
  - [Bench Registry](reference.architecture/bench-registry.md)
  - [Configure MCP Servers](reference.architecture/configure-mcp.md)
  - [Shared Agent Context](management/agentic/context/shared-context.md)
  - [Adopter Reconciliation](reference.architecture/adopter-reconciliation.md)
  - [Adopter Upgrade](reference.architecture/adopter-upgrade.md)

---

# Operations

- [Operations Index](operations/index.md)
  - [Procedure: git-sync - Git Workspace Sync](management/agentic/procedures/git-sync-runbook.md)
  - [Procedure: Sync Agent Definitions](management/agentic/procedures/sync-agent-definitions.md)
  - [Procedure: Configure Agent Namespace](management/agentic/procedures/configure-agents.md)
  - [Procedure: Sync Agent Config](management/agentic/procedures/sync-opencode-config.md)
  - [Procedure: Build and Publish mdBook](management/agentic/procedures/build-publish-mddocs.md)
  - [Procedure: Rotate Git PAT](management/agentic/procedures/rotate-git-pat.md)
  - [Procedure: Set Up mddoc Local Documentation Site](management/agentic/procedures/setup-mddoc.md)
  - [Procedure: Hook Rollback](management/agentic/procedures/hook-rollback.md)
  - [Procedure: Session Continuity](management/agentic/procedures/session-continuity.md)
  - [Procedure: Agent Session Tracking](management/agentic/procedures/agent-session-tracking.md)
  - [Runbook: secret-guard Hook](management/security/guardrails/secret-management/secret-guard.md)
  - [Runbook: Credential-Identity Guard](management/security/guardrails/credential-identity/credential-identity-guard.md)
  - [Procedure: check-links - Internal Link Validator](management/agentic/procedures/check-links-runbook.md)
  - [Procedure: Bench Recovery](management/agentic/procedures/bench-recovery.md)
  - [Procedure: AI-Assisted Session Commit Discipline](management/agentic/procedures/ai-doc-session-commit-discipline.md)
  - [Procedure: Agent Authoring Workflow](management/agentic/procedures/agent-authoring-workflow.md)
  - [Runbook: Review Ledger](management/assurance/reviews/ledger-runbook/review-ledger-runbook.md)
  - [Procedure: Session Reasoning Log](management/agentic/procedures/session-reasoning-log.md)

---

# FAQ

- [FAQ Index](faq/index.md)
  - [How Is the Project Workspace Managed?](faq/workspace-management.md)
  - [How Do I Quickly Get Oriented?](faq/orientation.md)
  - [How Do Diagrams Render and How Do I Build the Docs?](faq/docs-build.md)
  - [Which Git Hosts Does git-sync Support?](faq/git-sync-hosts.md)
  - [How Is Web Access Restricted?](faq/web-access-guardrails.md)

---

# Examples

- [Examples Index](examples/index.md)
  - [Ticket Lifecycle](examples/ticket-lifecycle.md)
  - [Bench Session Walkthrough](examples/bench-session-walkthrough.md)
  - [ADR Decision Process](examples/adr-decision-process.md)
  - [Release Process](examples/release-process.md)

---

# MCP Servers

- [MCP Servers](management/tooling/mcp/README.md)
  - [mcp-rag-docs](management/tooling/mcp/mcp-rag-docs/README.md)
  - [review-ledger](management/tooling/mcp/review-ledger/README.md)

---

# Scripts

- [Scripts Index](scripts/operations/index.md)
  - [git-sync.sh](scripts/operations/git-sync.md)
  - [sync-agent-config.sh](scripts/operations/sync-opencode-config.md)
  - [check-env.sh](scripts/operations/check-env.md)
  - [bench-status.sh](scripts/operations/bench-status.md)
  - [provision-bench.sh](scripts/operations/provision-bench.md)
  - [check-worktree-hygiene.sh](scripts/operations/check-worktree-hygiene.md)
  - [read-audit-log.sh](scripts/operations/read-audit-log.md)
  - [check-links.sh](scripts/operations/check-links.md)

- [MCP Tests](scripts/mcp-tests/README.md)
  - [run-all.sh](scripts/mcp-tests/run-all.md)
  - [test-mcp-rag-docs.py](scripts/mcp-tests/test-mcp-rag-docs.md)
  - [test-mcp-filesystem.sh](scripts/mcp-tests/test-mcp-filesystem.md)
  - [test-mcp-git.sh](scripts/mcp-tests/test-mcp-git.md)

- [Onboarding](scripts/setup/index.md)
  - [python-env.sh](scripts/setup/python-env.md)
  - [toolchain.sh](scripts/setup/toolchain.md)
  - [opencode.json - init-opencode-settings](scripts/setup/init-opencode-settings.md)
  - [phase2-dev-toolchain.sh](scripts/setup/phase2-dev-toolchain.md)
  - [verify-toolchain.sh](scripts/setup/verify-toolchain.md)

- [Hooks and Utilities](scripts/hooks-index.md)
  - [statusline-command.sh](scripts/statusline-command.md)
  - [update-summary-on-adr-write.py](scripts/update-summary-on-adr-write.md)
  - [reconcile-metadata-registry.py](scripts/reconcile-metadata-registry.md)

---

# Release Notes

- [Unreleased](management/delivery/releases/UNRELEASED.md)
- [v0.7.0](management/delivery/releases/v0.7.0.md)
- [v0.6.0](management/delivery/releases/v0.6.0.md)

---

# Backlog

- [Backlog](backlog.md)
