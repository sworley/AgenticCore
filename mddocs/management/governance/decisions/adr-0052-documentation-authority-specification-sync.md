---
category: Governance
---

# ADR-0052: Documentation Authority and Specification Synchronization

**Date:** 2026-12-31
**Status:** accepted
**Supersedes:** -
**Superseded by:** -

## Context

AgenticCore has three documentation layers: ADRs, an integrated specification
(`mddocs/AGENTICCORE_SPEC.md`), and derived documentation (runbooks,
procedures, references, agent context, and templates). `AGENTICCORE_SPEC.md`
previously claimed to govern over conventions while describing an older v0.4
harness, and derived docs drifted from both ADRs and the spec. That created a
memory-dependent authority problem: readers could not tell which source won
when they disagreed.

## Decision

### D1 - Authority order for documentation

1. **ADRs collectively are the decision authority.** Accepted ADRs define the
   durable decisions, constraints, and boundaries. ADR-0035 governs ADR
   evolution: released ADRs are never amended in place; a successor ADR
   supersedes them by rewriting the decision concisely.
2. **`mddocs/AGENTICCORE_SPEC.md` is the synchronized normative specification
   derived from the ADRs.** It is the quick-reference contract that synthesizes
   current accepted decisions into operational abstractions, schemas, hierarchy,
   and invariants. It is authoritative as a *derived specification* only when
   consistent with the accepted ADRs. If the spec and an ADR conflict, the ADR
   wins and the spec is corrected.
3. **All other `.md` documentation is derived from the SPEC.** Runbooks,
   procedures, references, context files, templates, and agent instruction
   surfaces must align with the spec and the ADRs it synthesizes. They may
   provide detailed procedures and examples but must not create a conflicting
   governing rule.

### D2 - Specification synchronization gate

Any change that touches governed behavior, schemas, benches, agent roles/personae,
workflows, Git/worktree authority, HIL gates, or documentation authority must:

- update `mddocs/AGENTICCORE_SPEC.md` in the same PR; or
- record an explicit `spec_impact: none` rationale in the PR/ticket.

The implementation is incomplete if the ADR/spec/derived-doc set disagrees.
Validation includes:

- `AGENTICCORE_SPEC.md` references only existing accepted/superseded ADRs;
- no stale "Codex placeholder/deferred" or contradictory status/version text;
- spec schemas and canonical names match the canonical agent metadata and
  generated adapters;
- `validate-docs.sh` (links, metadata, nav, mdbook) and tests pass.

### D3 - Derived documentation expectations

- `.core/agents/_context.md` is the short-form quick reference for agents and
  the HIL; it must be updated in the same change and reinforce the spec.
- `PROCESS.md`, `AGENT.md` and adopter root templates, `bench-model.md`,
  `agentic-workflow-overview.md`, `visual-overview.md`, `agent-roster.md`,
  `provision-worker-bench.md`, `bench-registry.md`, `task-queue-operations.md`,
  `ticket-lifecycle.md`, session checklists, and tooling/Codex docs must not
  contradict the spec.
- Agent bodies and generated adapters are derived surfaces too; persona/roster
  changes update `.agents/`, `.opencode/agents/`, `.codex/agents/`, and
  `.codex/README.md` together.
- Obsolete legacy content (v0.4 cluster/tier topology, old repo-per-team
  assumptions, the old Codex placeholder, and the separate POC lifecycle) is
  removed or clearly marked historical/non-normative in the spec.

### D4 - Spec metadata and authority footer

- `mddocs/AGENTICCORE_SPEC.md` uses consistent metadata: `document_type: spec`,
  `status: active`, and a version line that does not contradict the body.
- Its footer states the authority order above: ADR decisions govern; the spec is
  the derived normative reference; derived docs follow the spec.

## Consequences

**Positive:**

- Readers have one clear hierarchy: ADR decisions -> synchronized spec ->
  derived documentation.
- ADR changes cannot silently leave a stale authoritative specification.
- The quick-reference spec stays useful to the HIL and agents without becoming a
  competing authority.

**Negative / Trade-offs:**

- Every ADR/workflow/roster/schema change carries a spec-sync obligation.
- Some legacy spec sections must be rewritten or marked historical.

**Neutral:**

- ADR-0035 remains the evolution mechanism for ADRs; this ADR adds the
  specification synchronization contract around it.
- Ticket authority remains ADR > ticket > ad-hoc plan; the spec is a derived
  normative reference, not a replacement for ADRs.

## Implementation Notes

- `mddocs/AGENTICCORE_SPEC.md` is rewritten in the same PR as ADR-0050/0051/0053.
- `tests/test_spec_sync.py` checks the drift-prone spec surfaces and canonical
  names.
- The ADR/spec/derived-doc sync checklist is recorded in the specification and
  workflow docs.

## Related

- [ADR-0029: Documentation and Knowledge Taxonomy Adoption](adr-0029-documentation-taxonomy-adoption.md)
- [ADR-0035: ADR Evolution - Forward-Only Supersede and Historical Coexistence](adr-0035-adr-evolution-forward-only-supersede.md)
- [ADR-0050: Harness Command Structure, Workbench Authority, and Agent Persona Model](adr-0050-harness-command-structure-workbench-authority.md)
- [ADR-0051: Workbench Provisioning, Branch Retention, and Git Reconciliation](adr-0051-workbench-provisioning-branch-retention-git-reconciliation.md)
