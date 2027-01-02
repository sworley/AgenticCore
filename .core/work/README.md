# .core/work - Task Queue & Session State

This directory holds the machine-readable task queue used by `lead-engineer`
to orchestrate agent work, and the session-state notes used to resume work
across sessions.

Human-readable backlog: `mddocs/backlog.md`

Governance:
- `mddocs/management/governance/decisions/adr-0045-workspace-root-scratch-space-workbench-teardown.md`
  - repository structure, workspace boundary (supersedes ADR-0001)
- `mddocs/management/governance/decisions/adr-0029-documentation-taxonomy-adoption.md`
  - documentation/metadata taxonomy (metadata-first; physical conformance layer)
- `mddocs/management/governance/decisions/adr-0035-adr-evolution-forward-only-supersede.md`
  - ADR evolution (pre-release correction / released supersede)
- `mddocs/management/governance/decisions/adr-0046-session-state-working-files-contract.md`
  - session-state and working-files contract (this directory; D1-D5)
- `mddocs/management/governance/decisions/adr-0050-harness-command-structure-workbench-authority.md`
  - `.01` Lead-Engineer command/queue authority and bench command structure
- `mddocs/management/governance/decisions/adr-0051-workbench-provisioning-branch-retention-git-reconciliation.md`
  - ticket/branch bench provisioning, branch retention, and Git reconciliation
- `mddocs/management/governance/decisions/adr-0052-documentation-authority-specification-sync.md`
  - ADR > synchronized SPEC > derived-doc authority
- `mddocs/adr/adr-0014-project-slug-adr-ticket-governance.md`
  - AC-NNNN task slug and ADR ticket governance

Procedure: `mddocs/management/agentic/procedures/task-queue-operations.md`

## Files

| File | Purpose |
|------|---------|
| `../tasks.yaml` | The authoritative task queue - all agent-workable items with their current state |
| `tasks.yaml` | (archived copies, if any) - retained per-session snapshots |
| `README.md` | This file - schema reference for agents |
| `session-state-<date>.md` | Per-session resume notes - machine-local, gitignored (never commit) |

Benches are **peer `<project>.<NN>` git worktrees** outside the repo (`.00` HIL,
`.01` lead-engineer, `.02+` ephemeral worker benches) - never under `.core/work/`
or `.tmp`. Provisioning and teardown follow ADR-0045 D4/D12,
`mddocs/management/architecture/system/provision-worker-bench.md`, and
`bench-registry.yaml`.

## Task Schema

`tasks.yaml` is a top-level `tasks:` list. Each item:

```yaml
tasks:
  - id: <string>                 # Unified task id - AC-NNNN (ADR-0014)
    title: <string>              # Short human-readable title
    description: <string>        # What needs to be done; enough context to start
    acceptance_criteria: <str>   # What done looks like; used by lead-engineer for review
    adr: [ADR-NNNN]              # Optional - governing ADR(s); required for governed behavior (list at least one)
    priority: P0|P1|P2|P3        # P0 = critical/blocking, P1 = high, P2 = normal, P3 = low
    size: XS|S|M|L|XL            # XS < 1h, S 1-4h, M 4-8h, L 1-2d, XL > 2d
    agent: <agent-name>          # Specialist responsible (see the agent roster)
    status: <status>             # See lifecycle below
    branch: <string>|null        # Branch name when in_progress or later; null otherwise
    merged_to: <string>          # Integration branch where the final PR landed (e.g. dev)
    released_in: <string>        # Release tag that shipped the ticket (framework releases only)
    review: <object>             # Optional reviewer verdict records (docs-reviewer, security-reviewer, etc.)
    blocked_by: [<id>, ...]      # Ids that must reach `merged` before this starts
    created: YYYY-MM-DD
    updated: YYYY-MM-DD
    bench: ".01"|".02"|etc.      # Which bench worktree executed this task
    started_at: "YYYY-MM-DDTHH:MM:SS"  # When status → in_progress
    completed_at: "YYYY-MM-DDTHH:MM:SS" # UTC when marked merged in final PR (merge commit/SHA is authoritative)
    steps:                       # Checkbox sub-steps for within-ticket provenance
      - "[ ] Uncompleted step"
      - "[x] Completed step"
    labels:                      # Classification tags for filtering/reporting
      - <string>
    note: <string>               # Disposition note for cancelled/deferred tasks
    prompt_ref: <string>         # Short paraphrase/verbatim of the originating prompt
    lessons_learned:             # Memory file names or ADR refs generated from this task
      - <filename>
```

## Task Lifecycle

```
backlog -> ready -> claimed -> in_progress -> branch_ready -> awaiting_user_review -> accepted -> merged -> released
                                                                                              |
                                                                                         cancelled (any stage)
```

- `ready` is set by `.01` Lead-Engineer (the sole writer of `tasks.yaml`).
- `released` is the framework terminal state (curated onto a release and shipped to
  `main`, ADR-0026); adopters may stop at `merged`.
- `cancelled` is available at any stage, with the reason recorded in `note`.

## Session State Schema

Each `session-state-<date>.md` must re-affirm three facts in a **Decision Ledger**
block (close the file with it), so a compacted or restarted session does not
re-derive a plan that contradicts a prior decision. These are exactly the facts
that get lost across a long/compacted session.

### Decision Ledger (required block)

1. **Governing ADRs & release state.** For each ADR governing the active work,
   record **pre-release** (not on `main`, so it may be corrected in place per
   ADR-0035 D1) or **released** (on `main`, so supersede only per ADR-0035 D3).
2. **Authority order.** ADR > ticket (AC-*) > ad-hoc plan. Re-affirm it; a ticket
   never overrides a released ADR.
3. **Decisions + anchors.** Each decision-bearing change made this session, with
   the ADR(s) that authorize it. A decision with no ADR anchor is `UNANCHORED`:
   it is either a candidate for a new/amended ADR (surfaced to the HIL) or a change
   that must not persist.

## Rules

- Only `.01` (lead-engineer) writes to `tasks.yaml`; bench leads relay changes through
  `relay-pending.md`.
- `session-state-*.md` notes are machine-local (`.gitignore`) - never commit them;
  the durable decision record is the ADRs, tickets, and git history.
- Agent task work never happens directly in `.01`.
- A task moves from `in_progress` to `branch_ready` when the artifact is committed on
  the bench branch. A push is not a universal precondition: a remote is optional, so
  ADR-0046's push step applies only when a remote is configured; every push remains
  HIL-gated (ADR-0050/ADR-0051). Without a remote, committed work on the bench branch
  satisfies `branch_ready`.
- `accepted` requires explicit HIL approval - no agent may self-approve.
- The ticket's **final PR** records `status: merged`, `merged_to: <integration-branch>`
  (for framework tickets, `dev`), and `completed_at` in `tasks.yaml` in the same PR.
  The framework repository's `dev` branch is PR-only (ADR-0036), so the state lands
  atomically on merge; a closed/unmerged PR leaves `dev` unchanged. Earlier PRs for a
  multi-PR ticket leave it `in_progress`/`branch_ready`; do not create a separate
  bookkeeping PR solely to flip `merged`.
- On worktree teardown, `.01` removes the worktree only with HIL authorization and
  retains the branch; retire a branch only on explicit HIL direction (ADR-0051).
