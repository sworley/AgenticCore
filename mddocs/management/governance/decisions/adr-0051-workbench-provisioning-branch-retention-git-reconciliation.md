---
category: Governance
---

# ADR-0051: Workbench Provisioning, Branch Retention, and Git Reconciliation

**Date:** 2026-12-31
**Status:** accepted
**Supersedes:** -
**Superseded by:** -

## Context

The harness uses long-lived `.00`/`.01` worktrees and ephemeral `.02+` workbenches
(ADR-0045), with customer/project repositories kept in `.00` and gitignored by
`.01` (ADR-0028). Adoption provisions `.00` and preserves it across upgrades
(ADR-0048). ADR-0050 establishes that `.01` Lead-Engineer is the sole
Git/worktree authority and orchestrates `.00` and `.02+` bench management.

What was missing was a single workflow for:

- creating every bench through a ticket/branch process;
- letting the `.00` Lead-Engineer request another HIL-assisted workbench;
- retaining a branch when a bench is decommissioned;
- merging useful branches to `main` under governance;
- refreshing `.00` (and other worktrees) to the latest integrated commit;
- keeping remote configuration optional and HIL-decided.

## Decision

### D1 - Every bench is ticket/branch scoped

- Every bench, whether `.02+` or a `.00`-requested HIL-assisted workbench, is
  created through the standard ticket/branch process.
- The unit of work is recorded in `tasks.yaml` (or the `.00` request artifact
  that `.01` converts into a ticket); `.01` Lead-Engineer is the sole writer of
  `tasks.yaml`.
- A bench has one primary task/activity scope, a branch, a bench ID, and an
  AgenticTeam. The lead may orchestrate additional agents/skills inside that
  scope but does not create further benches.
- Bench IDs are sequential (`<project>.02`, `.03`, ...), provisioned by `.01`
  Lead-Engineer. `.00` is the long-lived HIL workbench.

### D2 - Standard and `.00` HIL-assisted request workflows

- **Standard `.02+` requests**: `.01` Lead-Engineer identifies a ready ticket,
  selects the next free bench ID, provisions the worktree/branch, records the
  bench in `bench-registry.yaml`, and updates `tasks.yaml`.
- **`.00` HIL-assisted requests**: the `.00` Lead-Engineer (`hil-assistant`
  persona) asks `.01` Lead-Engineer to provision a workbench for another HIL
  activity. `.01` validates/records the request (creating or updating the
  ticket/branch), selects the next free bench ID, and provisions it. The
  `.00` Lead-Engineer remains the HIL-facing coordinator for that activity.
- A `.00` request is a project-activity workflow, not a separate POC lifecycle.
  POC, COA, R&D, operational work, and delivery work are ordinary task types
  executed under the `.00` workbench model.
- `.00` source repositories remain cloned inside `.00` and gitignored by `.01`;
  they are never copied into `.01` management history.

### D3 - Bench team and scale-up

- Every bench is provisioned as a complete team: bench lead + its AgenticTeam
  around the assigned scope.
- Bench leads may orchestrate additional subagents and skills within their
  active bench, but may not provision new benches or modify Git worktree/ref/
  remote state.
- `.01` Lead-Engineer is the only role that scales out benches.

### D4 - Git and worktree ownership

- `.01` is the sole owner of Git worktree, branch, merge/rebase/reset, tag,
  hook, remote, and push operations.
- `.00` and `.02+` are linked worktrees of the `.01` repository. Bench agents
  may commit on their assigned bench branch (e.g., `workspace/owner` in `.00`
  or the ticket branch in `.02+`), but must not run worktree/branch/remote
  administration. `.00` agents explicitly yield all bench and Git worktree
  resolution to `.01`.
- A bench branch remains durable when its worktree is decommissioned. Removing
  the worktree does not delete the branch; the branch remains available for
  review, cherry-pick, or later integration.
- If the HIL determines the retained branch has value, `.01` Lead-Engineer
  integrates it into `main` under the applicable governance, review, and
  approval rules. Branches that are not selected remain retained unless the
  HIL explicitly retires them.

### D5 - Reconciliation and worktree refresh

1. HIL makes commits in `.00` on `workspace/owner` (or a bench lead commits on
   its ticket branch).
2. The bench lead yields to `.01` Lead-Engineer: no merge, push, rebase, reset,
   or worktree management in the bench.
3. `.01` Lead-Engineer reconciles the branch with the integration/main branch
   under HIL direction and applicable gates, then merges/pushes according to
   the repository policy. Pushes remain HIL-approved actions.
4. After a merge changes `main`, `.01` Lead-Engineer updates worktrees that
   need the latest commit, including `.00`, only under explicit HIL direction
   where Invariant 7 applies. The refresh must preserve untracked customer
   repositories and overlay files; never use `git clean -fdx` or an
   unreviewed destructive reset on `.00`.
5. `.00` remains HIL-owned and locked; agents never tear down or reprovision
   `.00` or `.01`.

### D6 - Remote policy

- Local Git is initialized at adoption and `main` is the local authoritative
  branch of the harness/project.
- A remote is optional. The HIL decides case by case whether to configure one;
  the harness does not require or enforce remote-backed backup or reference
  links beyond initial Git setup.
- If a remote is configured, `.01` Lead-Engineer owns remote configuration and
  push operations under HIL approval and the existing sanctioned-remote
  boundary rules. `.00` and `.02+` agents do not configure remotes or push.

## Consequences

**Positive:**

- All benches follow one provisioning and branch-retention model.
- `.00` can multitask HIL activities without tearing down the active `.00`
  session, by requesting additional `.01`-provisioned workbenches.
- Branch durability preserves abandoned or deferred research without forcing
  all branches onto `main`.
- Git/worktree administration stays with `.01`, eliminating linked-worktree
  ownership ambiguity and accidental `.00`/`.02+` ref corruption.

**Negative / Trade-offs:**

- `.00`-requested workbenches add a coordination round trip through `.01`.
- Retained branches require periodic HIL decisions on cleanup/selection.
- Refreshing `.00` requires careful handling of untracked customer repositories
  and skip-worktree overlays.

**Neutral:**

- ADR-0045 workspace-root, scratch-space, and teardown rules remain in force.
- ADR-0028 customer-plane provisioning and ADR-0048 `.00` preservation remain in
  force; this ADR defines the workflow around them.

## Implementation Notes

- `mddocs/AGENTICCORE_SPEC.md` contains the synchronized normative bench and
  workflow contract.
- `PROCESS.md` §6 and `_poc/README.md` are retired as a separate POC lifecycle;
  POC/COA/R&D are ordinary `.00` task types.
- `provision-worker-bench.md`, `bench-model.md`, `bench-registry.md`,
  `task-queue-operations.md`, `ticket-lifecycle.md`, and session checklists are
  updated to reference this workflow.

## Related

- [ADR-0050: Harness Command Structure, Workbench Authority, and Agent Persona Model](adr-0050-harness-command-structure-workbench-authority.md)
- [ADR-0045: Workspace Root, Scratch Space, and Workbench Teardown](adr-0045-workspace-root-scratch-space-workbench-teardown.md)
- [ADR-0028: Customer/Project Plane Provisioning](../../../adr/adr-0028-customer-plane-provisioning.md)
- [ADR-0048: Adoption-Time HIL Workspace Provisioning and Upgrade Preservation](adr-0048-adoption-hil-workspace-provisioning-upgrade.md)
