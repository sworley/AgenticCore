---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Architecture
purpose: Bench model - git worktree isolation
---

# Bench Model

## Overview

The bench model uses **git worktrees** to provide isolated, parallel workspaces for
different roles and tasks. Each bench is a checked-out worktree on a named branch.

## Namespace Hierarchy

| Namespace | Role | Lifecycle | Owner |
|---|---|---|---|
| `.00` | Long-lived HIL workbench / project-activity plane | Long-living | HIL; lead-engineer agent with `hil-assistant` persona |
| `.01` | Management repo / top agent bench | Long-living | lead-engineer agent under HIL (`baseline-steward` persona in framework repo) |
| `.02`+ | Worker workbenches | Ephemeral (per task/branch) | lead-engineer bench lead with its AgenticTeam |

## Bench Patterns

| Pattern | Namespace | Purpose | Bench-Lead Agent |
|---|---|---|---|
| Pattern H | `.00` | Long-lived HIL workbench - daily HIL activity, oversight, coordination | `lead-engineer` with `hil-assistant` persona |
| Pattern A | `.02`+ | Ticket/branch-scoped management or project work | `lead-engineer` with bench AgenticTeam |
| Pattern W | `.00` | Retired legacy compatibility alias (`attendant`) | retired; use `.00` Lead-Engineer / `hil-assistant` |

## Customer / Project Plane (`.00`)

Customer/project work is performed in the **long-standing `.00` worktree** (the
HIL workbench led by the `.00` Lead-Engineer under the `hil-assistant` persona).
A git worktree materializes only **tracked** files, and customer repositories are
listed in the management repo's `.gitignore` (the ADR-0006 hard boundary), so a
fresh `.02+` worktree never contains customer code. Therefore:

1. The HIL / `.00` Lead-Engineer clones the customer/project repositories needed
   **into `.00`**.
2. `.01` adds each customer repo to the **management `.gitignore`** so customer code
   never enters management history.
3. Because `.00` is long-standing (never torn down), the cloned repositories persist
   there.
4. Work intentionally left out of the customer repo is captured on a
   **management-repo branch (`.01`)** for review, test, and integration to `main`.
5. For additional HIL-assisted activities, the `.00` Lead-Engineer requests another
   workbench from `.01` Lead-Engineer; `.01` provisions it through the standard
   ticket/branch workflow. POC/COA/R&D are ordinary task types under `.00`.

Consequently, `.02+` worktrees are reserved for **ticket/branch-scoped work on
tracked content**. See [ADR-0028](../../../adr/adr-0028-customer-plane-provisioning.md),
[ADR-0050](../../governance/decisions/adr-0050-harness-command-structure-workbench-authority.md),
and [ADR-0051](../../governance/decisions/adr-0051-workbench-provisioning-branch-retention-git-reconciliation.md).

## Bench Files - Disk-Local vs. Generated vs. Registry

Each bench has a disk-local convenience file and generated instruction surfaces.
Durable bench provenance lives in `bench-registry.yaml`, not in these files:

| File | Type | Committed | Purpose |
|---|---|---|---|
| `.bench/assignment.md` | Disk-local, tool-agnostic | No - gitignored, regenerable | TICKET, BRANCH, PATTERN, TASK. A convenience file read by bench tools inside this live worktree. Not the durable record - see `bench-registry.yaml`. |
| `AGENT.md` | Generated instruction surface | Pattern-dependent (see below) | Bench instruction overlay generated at provision time from the pattern template; read by OpenCode. Pattern A and Pattern H: not committed (skip-worktree applied). Pattern W (retired legacy): committed to bench branch. |
| `AGENTS.md` | Generated instruction surface | Pattern-dependent (see below) | Generated mirror of the bench `AGENT.md`; read by Codex (ADR-0053). Always provisioned alongside `AGENT.md` regardless of the selected runtime. Pattern A and Pattern H: not committed (skip-worktree applied). Pattern W (retired legacy): committed to bench branch. |

`provision-bench.sh` creates `.bench/assignment.md` and **both** instruction surfaces
automatically, with `AGENTS.md` byte-identical to `AGENT.md`. `.bench/assignment.md` is
written to disk only - it is gitignored, so it is never staged or committed by any
pattern. For Pattern A and Pattern H benches, `AGENT.md` and `AGENTS.md` are also
written to disk only - skip-worktree is applied at provision time so they cannot be
accidentally staged or committed. For Pattern W benches, both are committed to the
bench branch immediately after generation. If the bench worktree is rebuilt, regenerate
both from `.bench/assignment.md` and the appropriate pattern template.

Both files travel together so an operator can switch between OpenCode and Codex without
reprovisioning the bench: OpenCode reads the bench `AGENT.md` through its instructions
chain, and Codex reads the bench `AGENTS.md` as project instructions. The same rule
applies at adoption/export time: the repository always ships both root `AGENT.md` and
`AGENTS.md`, synchronized from the adopter root template regardless of `--tool`.

Pattern H additionally overlays `opencode.json` in the `.00` worktree - the canonical file piped
through `jq '.default_agent = "hil-assistant"'`, written to disk with skip-worktree applied, never
committed. No other pattern touches `opencode.json`. See
[Provision Worker Bench - Pattern H](../system/provision-worker-bench.md#pattern-h--provisioning-the-00-hil-worktree)
for the in-place refresh and adopter-repair procedures.

## Rules

- `.00` and `.01` are **never torn down**
- `.00` (HIL workspace) is provisioned by fresh adoption (`adopt.sh` Step 9) or explicit HIL direction; agents never auto-provision or modify `.00` (Invariant 7)
- Every bench is a complete AgenticTeam around one task/activity; bench leads orchestrate local agents/skills inside their bench but do not create new benches
- Only `.01` Lead-Engineer provisions/scales benches and owns Git/worktree/branch/merge/remote/push operations
- `.00` Lead-Engineer requests additional HIL-assisted workbenches through `.01` Lead-Engineer
- Bench teardown requires **HIL authorization** - check `locked` field before `git worktree remove`; the branch remains durable after worktree removal
- `AGENT.md` and `AGENTS.md` are generated together at provision time and kept identical; Pattern A and Pattern H apply skip-worktree (not committed); retired Pattern W compatibility commits both to the bench branch
- Pattern H additionally overlays `opencode.json` with skip-worktree applied (not committed)
- `.bench/assignment.md` is gitignored and disk-local - never committed to any bench branch; `bench-registry.yaml` is the canonical, durable, queryable per-bench provenance record (ADR-0012 amendment, TC-056)
- Bench leads may not write to `.01` namespace or `tasks.yaml`
- Local Git is initialized at adoption; remote is optional and HIL-decided

## Worktree Layout (Example)

The layout below illustrates **this framework's own** repository - the branch names
shown (`main`, `feat/...`, `docs/...`) are the framework's own convention, not a
requirement. An adopter maps `.01` to whichever integration branch their own project
uses.

```
~/dev/
├── AgenticCore.01/       ← .01 - lead-engineer (framework's own: dev branch; main at release cutover only)
├── AgenticCore.00/       ← .00 - HIL (workspace/owner branch)
├── AgenticCore.02/       ← .02 - worker (feat/TC-004-some-task)
└── AgenticCore.03/       ← .03 - worker (docs/TC-005-another-task)
```

`provision-bench.sh` creates worker benches by branching from the current `.01`
branch (HEAD) - see the comment above `git worktree add` in the script - so bench
provisioning works correctly under any adopter branch strategy; the framework does
not require `main`/`dev`.

## Provisioning a Worker Bench

See the runbook: [Provision Worker Bench](../system/provision-worker-bench.md)

Quick reference:
```sh
# From .01 (main):
./mddocs/scripts/provision-bench.sh \
  --bench 02 --ticket AC-NNNN --type feat --slug short-slug \
  --task "Brief description of the task"
# provision-bench.sh creates .bench/assignment.md (gitignored, disk-local, not committed) and both AGENT.md + AGENTS.md (generated bench overlays; Pattern A/H: skip-worktree, not committed; Pattern W legacy: committed)
# Register in bench-registry.yaml
# Update tasks.yaml with bench assignment
```

Pattern H (`.00`) uses a separate, argument-light invocation - see
[Pattern H - provisioning the .00 HIL worktree](../system/provision-worker-bench.md#pattern-h--provisioning-the-00-hil-worktree):
```sh
./mddocs/scripts/provision-bench.sh --pattern h
```

## Teardown

```sh
# 1. Verify all artifacts committed on the bench branch
git -C "$BENCH_DIR" status

# 2. Get HIL authorization ("tear down .02")
#    (never tear down .00 or .01, and never remove a locked worktree)

# 3. Remove the worktree (requires authorization + locked check)
git worktree remove "$BENCH_DIR"

# 4. Retain the bench branch (ADR-0051) - do NOT delete it on teardown
#    Retire a branch only on explicit HIL direction.

# 5. Update bench-registry.yaml status to torn_down
```
