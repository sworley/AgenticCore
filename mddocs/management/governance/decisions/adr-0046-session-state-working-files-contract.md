---
category: Governance
---

# ADR-0046: Session State and Working-Files Contract

**Date:** 2026-12-28
**Revised:** 2026-12-29 (pre-release correction of D2: final ticket PR records `merged` state; `completed_at` convention; session close verifies state)
**Status:** accepted
**Supersedes:** -
**Superseded by:** -

## Context

The `.core/work/` working files are central to session continuity and task
orchestration, but their rules lived only in operational documents:
`.core/work/README.md` (task schema, lifecycle, Session State Schema),
`mddocs/management/agentic/procedures/task-queue-operations.md`,
`AGENT.md`, the session-close checklist, and `.gitignore`.

The 2026-12-28 `.core` / working-files audit (AC-0031 through AC-0035) resolved
five concrete contradictions between those documents (session-state tracking,
the phantom `next-release-notes.md` scratch, stale ADR/taxonomy references,
unenforced Decision Ledger, worktree-location guidance). The remaining gap was
authority: the contract itself had no ADR anchor.

The governing records only cover parts of it:

- **ADR-0045** D1 places session state and the task queue in `.core/work/` and
  `tasks.yaml`; D10 (revised 2026-12-28) names `.core/` a sanctioned durable
  home and `.core/work/session-state-*.md` machine-local/gitignored; D4/D12
  define the peer `<project>.<NN>` bench model.
- **ADR-0014** (accepted, released) governs the `AC-NNNN` task slug and ADR
  ticket governance.
- **ADR-0029** (accepted, released) is the metadata-first documentation
  taxonomy; **ADR-0035** (accepted, released) is the forward-only ADR-evolution
  convention.

What remained unanchored (documented only in `.core/work/README.md`, procedures,
`AGENT.md`, or `.gitignore`):

- the working-files inventory and each file's tracked vs machine-local status;
- the task schema, lifecycle, and transition rules (only `.01` writes
  `tasks.yaml`; agent task work never directly in `.01`; `branch_ready` only
  after commit + push; `accepted` only by explicit HIL approval);
- the Session State Schema and its required **Decision Ledger** block (added
  2026-12-07 in commit `072c60fd` / "governance hardening");
- the authority order (ADR > ticket > ad-hoc plan) and the principle that the
  harness, taxonomy, guardrails, frontmatter/metadata, and decisions improve
  continually and are never weakened.

Per the authority-first rule, a rule that is not ADR-anchored is a candidate
for a new/amended ADR and must not persist unanchored. This ADR anchors the
working-files contract in the current decisions home
(`mddocs/management/governance/decisions/`, ADR-0029 D1/D2, ADR-0035 D5).

## Decision

### D1 - Working-files inventory and tracking

`.core/work/` holds the following working files:

| File | Role | Tracking |
|---|---|---|
| `.core/work/README.md` | Schema reference for agents (task schema, lifecycle, Session State Schema, rules) | **tracked** |
| `tasks.yaml` (repo root) | Authoritative task queue - all agent-workable items with current state | **tracked** |
| `.core/work/tasks.yaml` | Archived copies / per-session snapshots (if any) | tracked when retained |
| `.core/work/session-state-<date>.md` | Per-session resume notes (machine-local; may contain local absolute paths) | **machine-local, gitignored - never committed** |
| `relay-pending.md` | Cross-bench relay queue written by worker benches | **bench-local, gitignored** |
| `.core/work/pr-dev-integration*.md` | PR description drafts prepared for HIL copy/paste (PR courtesy rule) | **tracked** |

- There is **no** `.core/worktrees/` and no release-notes scratch under
  `.core/work/`: benches are peer `<project>.<NN>` git worktrees outside the
  repo, never under `.core/work/` or `.tmp` (ADR-0045 D4/D12), and
  `mddocs/management/delivery/releases/UNRELEASED.md` is the single running
  release-notes draft (ADR-0039; version-agnostic until the release cut).
- `.core/` is a sanctioned durable home (ADR-0045 D10); `.tmp/` alone is the
  disposable scratch space (ADR-0045 D9/D13).
- The durable decision record is the ADRs, tickets, and git history - never the
  machine-local session-state note.

### D2 - Task schema, lifecycle, and transition rules

- `tasks.yaml` is a top-level `tasks:` list; fields are documented in
  `.core/work/README.md` (id `AC-NNNN` per ADR-0014, title, description,
  acceptance_criteria, adr, priority, size, labels, agent, status, branch,
  merged_to, bench, blocked_by, created/updated, started_at/completed_at, steps,
  note, prompt_ref, lessons_learned).
- Lifecycle:
  `backlog → ready → claimed → in_progress → branch_ready → awaiting_user_review → accepted → merged`,
  with `cancelled` available at any stage.
- Only `.01` (lead-engineer) writes `tasks.yaml`; agent task work never happens
  directly in `.01` (worker benches act in their own worktrees and relay).
- A task moves from `in_progress` to `branch_ready` only when the artifact is
  committed and pushed.
- `accepted` requires explicit HIL approval - no agent may self-approve.
- **Final state is recorded in the ticket's final PR (single-PR finalization).**
  The PR that carries the last change for a ticket sets `status: merged`,
  `merged_to: dev`, and `completed_at` in `tasks.yaml` in the same commit series.
  Because `dev` is PR-only (ADR-0036), the state change lands atomically with the
  work only when the HIL merges the PR; a closed, rejected, or unmerged PR never
  changes the state on `dev`. Earlier PRs for a multi-PR ticket leave it
  `in_progress` (or `branch_ready`); only the final PR marks it `merged`. No
  separate bookkeeping PR is created solely to flip `merged`.
- `completed_at` is the UTC timestamp at which the ticket is marked `merged` in
  its final PR commit; the authoritative merge event remains the PR merge
  commit/SHA in git history.
- End-of-session bookkeeping records `released` state and verifies/corrects any
  late task state through the normal branch/PR flow; a ticket never overrides a
  released ADR.
- Operational procedure: `mddocs/management/agentic/procedures/task-queue-operations.md`.

### D3 - Session State Schema and Decision Ledger

Every `.core/work/session-state-<date>.md` must close with a **Decision Ledger**
block re-affirming three facts:

1. **Governing ADRs & release state.** For each ADR governing the active work,
   record **pre-release** (not on `main` → correct in place per ADR-0035 D1) or
   **released** (on `main` → supersede only via a new ADR per ADR-0035 D3).
2. **Authority order.** ADR > ticket (AC-*) > ad-hoc plan; a ticket never
   overrides a released ADR.
3. **Decisions + anchors.** Each decision-bearing change with the ADR(s) that
   authorize it; a decision with no ADR anchor is `UNANCHORED` and is either a
   candidate for a new/amended ADR (surfaced to the HIL) or must not persist.

The session-close checklist (Step 6) wires the requirement and its grep
verification (`grep -q '^## Decision Ledger' .core/work/session-state-$(date +%Y-%m-%d).md`).
The notes are machine-local and never committed (D1); they are resume aids, not
the durable record.

### D4 - Authority order and non-weakening principle

- **Authority order:** ADR > ticket (AC-*) > ad-hoc plan. An accepted ADR is the
  backbone; tickets are point-in-time; an ad-hoc plan is only a proposal. A
  ticket never overrides a released ADR.
- If a plan would contradict an accepted ADR or create a home/rule the backbone
  does not sanction, stop and surface it as a supersession/amendment question to
  the HIL (ADR-0035).
- **Non-weakening principle:** the framework/harness - its taxonomy, guardrails,
  frontmatter/metadata, and decisions - improves continually. Every change must
  strengthen or improve what is already in place and must **never weaken** it or
  add risk. Released ADRs are never edited in place; a new ADR subsumes the full
  data set of the prior decision forward and is recorded in the supersession
  ledger (ADR-0035 D1-D5).

### D5 - Relationships and precedence

This ADR builds on and cross-references - and does not supersede or override -
the following decisions:

- **ADR-0045** - D1 (`.core/work/` + `tasks.yaml` location), D4/D12 (peer
  `<project>.<NN>` bench model), D9/D10/D13 (scratch vs durable home;
  session-state local-only; session-close scrub).
- **ADR-0014** - `AC-NNNN` task slug and ADR ticket governance.
- **ADR-0029** - metadata-first documentation taxonomy and physical conformance.
- **ADR-0035** - forward-only ADR evolution, supersession ledger, retire gate.
- **ADR-0039** - release versioning; `UNRELEASED.md` is the version-agnostic
  running draft until the release cut.

`.core/work/README.md` and `mddocs/management/agentic/procedures/task-queue-operations.md`
carry the operational detail of this contract. On conflict, this ADR and the
governing ADRs it references prevail (ADR > ticket > ad-hoc plan).

## Consequences

**Positive:**

- The working-files contract has a single ADR anchor in the current decisions
  home; previously unanchored rules (inventory tracking, task lifecycle, Decision
  Ledger, authority order) become governed decisions.
- The non-weakening principle and authority order are recorded in the decision
  backbone as well as in AGENT.md.
- Session-state notes remain machine-local and privacy-safe while their durable
  content is anchored in ADRs, tickets, and git history.

**Negative / Trade-offs:**

- One more governance record to maintain; operational detail still lives in
  `.core/work/README.md` and the procedure, so the two must stay in sync.
- ADR-0046 is pre-release until it reaches `main`; it may be corrected in place
  (`Revised:`) until then (ADR-0035 D1), and after release any change requires a
  new superseding ADR.

**Neutral:**

- No rule's substance is changed relative to the Gap 1-5 resolutions
  (AC-0031 through AC-0035); no ADR is superseded.
- Existing ADRs remain governing for their areas (D5).

## Implementation Notes

- Anchored by the 2026-12-28 `.core` / working-files audit: AC-0031 through
  AC-0035 (Gaps 1-5) resolved the contradictions; this ADR-0046 / AC-0036 is
  Gap 6 (authority anchor).
- Bookkeeping: active decision index row, `mddocs/nav.yaml` entry,
  `mddocs/SUMMARY.md` generated via `mddocs/scripts/generate-summary.py`,
  `knowledge-map.md` regenerated, `.core/work/README.md` Governance list cites
  ADR-0046. No supersession-ledger entry (this ADR supersedes nothing).
- `validate-docs.sh` ALL GATES PASS; `reconcile-metadata-registry --check` CLEAN;
  `mdbook build` clean.
- Pre-release D2 correction (AC-0039, 2026-12-29): the ticket's final PR records
  `status: merged` / `merged_to` / `completed_at` atomically; session close
  verifies state instead of flipping `merged` in a separate bookkeeping PR.
