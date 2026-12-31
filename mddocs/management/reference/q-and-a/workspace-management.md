---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Reference
purpose: Q&A on how the project workspace is managed
---

# FAQ: How is the project workspace managed?

**Question (2026-11-02 session):** "Please elaborate on how the project workspace
is managed."

## Answer

The workspace is one git repository governed by a **git-worktree bench hierarchy**.
It is managed at three layers:

1. **Physical layout** - the repo is split into long-living namespaces and ephemeral
   worker benches, each a checked-out worktree on its own branch.
   - `.00` - long-lived HIL workbench / project-activity plane, led by `lead-engineer` under the `hil-assistant` persona (never torn down)
   - `.01` - lead-engineer management plane, top agent under the HIL (long-lived, never torn down)
   - `.02`+ - worker workbenches (ephemeral, per-ticket; complete AgenticTeam per bench)

2. **Provenance** - durable, queryable per-bench state lives in
   [`bench-registry.yaml`](../../architecture/system/bench-registry.md) (branch, task, pattern, `locked`
   flag, status). The disk-local `.bench/assignment.md` is regenerable and gitignored;
   it is *not* the durable record.

3. **Operational tooling** - a small set of scripts drives the lifecycle:
   - [`provision-bench.sh`](../../../scripts/operations/provision-bench.md) creates benches
     from the current `.01` HEAD and generates per-bench files.
   - [`git-sync.sh`](../../../scripts/operations/git-sync.md) clones/updates every project
     in a Git group, mirroring the namespace structure (`sync` mode) or pulling
     locally without the API (`update` mode).
   - Session-open/close checklists enforce workspace hygiene before and after each
     working session (environment checks, hook wiring, clean `dev`/`main` tree,
     bench status, task-queue scan).

Because the model is documentation-first and HIL-gated, every structural change -
provisioning a bench, integrating a branch, or tearing one down - is preceded by a
runbook step and requires explicit human authorization.

## Key Rules

- `.00` and `.01` are never torn down.
- Only `.01` Lead-Engineer provisions/scales benches and owns Git/worktrees/branches/
  remotes/merges/pushes. Every `.02+` bench is ticket/branch-scoped with a complete
  AgenticTeam around one task/activity (ADR-0050/ADR-0051).
- `.00` Lead-Engineer requests additional HIL-assisted workbenches through `.01`
  (standard ticket/branch workflow); POC/COA/R&D are ordinary task types.
- Teardown requires **HIL authorization**; check the `locked` field before
  `git worktree remove`. Worktree removal does not delete the branch - branches remain
  durable unless the HIL explicitly retires them.
- The lead-engineer (`.01`) is the sole writer of `tasks.yaml`; bench leads cannot
  write to `.01` or `tasks.yaml`.
- Local Git is initialized at adoption; a remote is optional and HIL-decided.
- Synced top-level directories must be in `.gitignore` (see
  [`git-sync-runbook.md`](../../agentic/procedures/git-sync-runbook.md#gitignore-requirement)).

## Canonical References

- [Bench Model](../../architecture/bench/bench-model.md)
- [Repository Structure](../adoption/repository-structure.md)
- [Provision Worker Bench](../../architecture/system/provision-worker-bench.md)
- [Bench Registry](../../architecture/system/bench-registry.md)
- [Task Queue Operations](../../agentic/procedures/task-queue-operations.md)
- [Session Open Checklist](../../agentic/procedures/session-open-checklist.md)
- [Session Close Checklist](../../agentic/procedures/session-close-checklist.md)
- [git-sync Runbook](../../agentic/procedures/git-sync-runbook.md)
- [Session Continuity Runbook](../../agentic/procedures/session-continuity.md)

## Provenance

- **Session:** 2026-11-02 - "project workspace management" Q&A (AgenticCore v0.5.0).
- **Related ADRs:** ADR-0045 (bootstrap architecture / workspace boundary; supersedes
  ADR-0001), ADR-0046 (session-state/working-files contract), ADR-0050 (command
  structure/workbench authority/persona model), ADR-0051 (workbench provisioning,
  branch retention, Git reconciliation), ADR-0052 (documentation authority/spec sync),
  ADR-0007 (bench scope isolation), ADR-0015 (distribution & adoption), ADR-0026
  (release-branch curation).
