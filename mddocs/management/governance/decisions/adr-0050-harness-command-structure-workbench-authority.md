---
category: Governance
---

# ADR-0050: Harness Command Structure, Workbench Authority, and Agent Persona Model

**Date:** 2026-12-31
**Status:** accepted
**Supersedes:** ADR-0019
**Superseded by:** -

## Context

The role hierarchy, persona convention, bounded-context worker axiom, reviewer
ledger, and delegation-autonomy decisions were consolidated in ADR-0019. In
practice, the harness also accumulated separate `hil-assistant`,
`baseline-steward`, and `attendant` agent entries that drifted into role
authorities of their own. That obscured the simple command structure:

- the HIL owns the harness;
- `.01` Lead-Engineer is the top agent under the HIL and is responsible for the
  management level and project coordination for `<project>.01`, as well as
  coordinating `.00` and `.02+` bench orchestration and bench management;
- every other bench lead coordinates upward through `.01` Lead-Engineer;
- a bench lead orchestrates its own bench team but does not scale out benches
  or manage Git/worktrees.

This ADR consolidates ADR-0019 and records the current command, persona, bench
authority, and communication model.

## Decision

### D1 - Command structure

- The **HIL** is owner and final authority for the harness.
- **`.01` Lead-Engineer** is the top agent under the HIL. The persona is
  `lead-engineer` for an adopter project `.01` and `baseline-steward` for the
  framework `.01`.
- The `.01` Lead-Engineer owns the management plane for `<project>.01`, the task
  queue, the bench lifecycle, and all Git/worktree administration for the
  repository. It coordinates `.00` and `.02+` bench orchestration and bench
  management.
- **`.00`** is the long-lived HIL-owned workbench. Its lead agent works directly
  with the HIL and uses the `hil-assistant` persona.
- **`.02+`** are worker benches. Each has a bench lead subordinate to `.01`
  Lead-Engineer.
- No bench lead other than `.01` Lead-Engineer may create, scale, remove, or
  administer Git worktrees/branches/remotes, or create additional benches.
  Bench leads may orchestrate additional agents and skills within their own
  active bench.

### D2 - Agent versus persona

- **`lead-engineer` is the canonical lead agent role.** It is the agent
  authority at every bench; persona/scope is selected by bench context.
- **Personae are not separate agent authorities:**
  - `lead-engineer` persona - adopter project `.01` and `.02+` bench leads;
  - `baseline-steward` persona - framework `.01` lead;
  - `hil-assistant` persona - `.00` HIL workbench lead.
- Runtime adapters may emit persona-bound agent IDs for compatibility with a
  runtime's agent selector, but those IDs are overlays of the canonical
  `lead-engineer` role and carry no independent command authority.
- **`attendant` is retired.** Its `.00` customer/project facilitation duties are
  subsumed by the `.00` Lead-Engineer under the `hil-assistant` persona. No new
  bench pattern or role may reintroduce `attendant` as a separate authority.
- The shared agent context (`.core/agents/_context.md`) is the short-form
  quick reference for this model; the normative specification is
  `mddocs/AGENTICCORE_SPEC.md`.

### D3 - Bench teams and scaling authority

- Every bench is provisioned as a complete team around one task or activity:
  bench lead plus its AgenticTeam (specialist agents as needed).
- Team members scale up inside the active bench through the bench lead's own
  orchestration (additional subagents, skills, and tools), not by creating new
  benches.
- Only `.01` Lead-Engineer provisions new benches:
  - `.02+` benches are requested through the standard ticket/branch bench
    workflow;
  - a `.00` Lead-Engineer requests an additional HIL-assisted workbench
    through `.01` Lead-Engineer using the `.00` request workflow in ADR-0051.
- No bench may perform Git/worktree management or bench scale-out.

### D4 - Communication and HIL traffic

| Path | Purpose |
|---|---|
| HIL <-> `.01` Lead-Engineer | Tasking, approvals, merges, pushes, remote decisions, bench lifecycle, cross-bench decisions |
| HIL <-> `.00` Lead-Engineer (`hil-assistant`) | Direct local `.00` workbench interaction, HIL task direction, and daily HIL activity |
| `.01` Lead-Engineer <-> `.00` Lead-Engineer | Cross-plane handoffs, `.00` workbench requests, branch reconciliation, and `.00` refresh |
| `.01` Lead-Engineer <-> `.02+` bench leads | Task assignment, status, relay, and integration |
| Bench lead <-> bench AgenticTeam | Local orchestration inside that bench |

- HIL traffic for formal tasking, merges, pushes, remote work, bench lifecycle,
  and cross-bench decisions is routed through `.01` Lead-Engineer.
- The exception is direct HIL interaction with the `.00` local bench; `.00`
  still yields Git/worktree/remote/task-queue authority to `.01`.
- No `.02+` bench reports directly to the HIL; no lateral bench-to-bench
  coordination outside `.01`.

### D5 - Git and worktree authority

- `.01` is the **sole repository and Git-worktree authority**: worktree
  add/remove/prune, branch lifecycle, merge/rebase/reset, tags, hooks, remote
  configuration, and push.
- `.00` and `.02+` are linked worktrees of the `.01` repository. Agents in
  those worktrees may commit on their assigned bench branch, but must yield
  worktree/branch/remote administration to `.01`.
- HIL commits in `.00` on `workspace/owner` are reconciled by `.01`
  Lead-Engineer; `.01` merges/pushes under HIL approval and refreshes `.00`
  when directed. The workflow is defined in ADR-0051.
- Local Git is initialized at adoption. A remote is optional and is a
  case-by-case HIL decision; the harness does not require or question a remote
  beyond initial setup.

### D6 - Bounded-context worker axiom and reviewer gates

- Agents are bounded-context workers. Each agent maximizes depth in its
  assigned domain and minimizes cross-cutting context. The lead role at each
  bench is the sole stateful coordinator for that bench.
- Worker agents receive work, execute it, and return results. They do not hold
  cross-session state, coordinate laterally with peer benches, or route work
  independently.
- Reviewer gates remain two-role: implementers write and evaluators issue
  verdicts only. The review ledgers and delegation-autonomy rules from ADR-0019
  remain in force: structural reviews are delegated autonomously where policy
  requires them, findings are logged in the review ledgers, and the HIL
  receives a consolidated sign-off package before commit/merge. No agent may
  self-approve work.

## Consequences

**Positive:**

- One canonical command model: HIL -> `.01` Lead-Engineer -> bench leads ->
  bench AgenticTeams.
- Agent versus persona confusion is removed; `lead-engineer` is the canonical
  lead agent and `attendant` is retired.
- Bench leads have clear local orchestration authority without Git or
  scale-out ambiguity.
- `.01` is the single integration and worktree authority, preserving safe
  reconciliation and rollback.

**Negative / Trade-offs:**

- Runtime adapters may retain persona-bound IDs (`hil-assistant`,
  `baseline-steward`) as compatibility overlays; operators must remember the
  canonical agent authority is `lead-engineer`.
- Every `.00` workbench request requires a round trip through `.01`
  Lead-Engineer, which is deliberate coordination cost.

**Neutral:**

- ADR-0045 workspace/scratch/teardown rules, ADR-0028 customer-plane
  provisioning, and ADR-0048 `.00` adoption/upgrade preservation remain in force
  and are referenced, not restated here.
- ADR-0037 agent maturity classifications are unaffected except where role
  labels are renamed to personae in derived documentation.

## Implementation Notes

- `mddocs/AGENTICCORE_SPEC.md` is updated to carry this command model as the
  synchronized normative specification.
- `PROCESS.md`, `.core/agents/_context.md`, `agent-roster.md`,
  `bench-model.md`, `visual-overview.md`, and agent templates are derived from
  the specification and updated in the same PR.
- ADR-0051 defines workbench provisioning, branch retention, `.00` request
  workflow, and Git reconciliation. ADR-0052 defines documentation authority
  and specification synchronization.

## Related

- [ADR-0019: Agentic Role Hierarchy, Persona Convention, Bounded-Context Worker Axiom, Reviewer Ledger as Framework Primitive, and Delegation Autonomy Boundary](../../../adr/adr-0019-role-hierarchy-persona-convention-security-audit-contract.md)
- [ADR-0028: Customer/Project Plane Provisioning](../../../adr/adr-0028-customer-plane-provisioning.md)
- [ADR-0045: Workspace Root, Scratch Space, and Workbench Teardown](adr-0045-workspace-root-scratch-space-workbench-teardown.md)
- [ADR-0048: Adoption-Time HIL Workspace Provisioning and Upgrade Preservation](adr-0048-adoption-hil-workspace-provisioning-upgrade.md)
- [ADR-0051: Workbench Provisioning, Branch Retention, and Git Reconciliation](adr-0051-workbench-provisioning-branch-retention-git-reconciliation.md)
- [ADR-0052: Documentation Authority and Specification Synchronization](adr-0052-documentation-authority-specification-sync.md)
