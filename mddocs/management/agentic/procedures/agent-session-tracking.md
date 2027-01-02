---
document_type: procedure
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Track agent session state
---

# Procedure: Agent Session Tracking

**Category:** Platform & Developer Tooling
**Last Updated:** 2026-12-31
**Owner:** baseline-steward (`.01`)

## Overview

Specialist subagents are stateless - each spawned agent starts with no memory of prior
work. AgenticCore bridges that gap with durable, governed tracking surfaces:

| Surface | Mechanism | Survives session? | Location |
|---------|-----------|-------------------|----------|
| Task queue | Authoritative work record | Yes | `tasks.yaml` (`.01` sole writer) |
| Cross-session resume note | Machine-local session state + Decision Ledger | Yes (local) | `.core/work/session-state-<date>.md` (gitignored) |
| Cross-bench relay | Bench-local request/status queue | Yes (bench-local) | `relay-pending.md` (gitignored) |
| Review evidence | Review-ledger MCP servers | Yes | `.core/review-ledger/{security,reviews}/` |
| Reasoning log (optional) | Runtime hook output | Yes (local) | `_scratch/sessions/` (gitignored) |

The durable decision record is the ADRs, tickets, and git history - never a
machine-local note (ADR-0045/ADR-0046). `.01` Lead-Engineer is the sole writer of
`tasks.yaml`; bench leads relay changes through `relay-pending.md` (ADR-0050/ADR-0051).

---

## Prerequisites

- Access to the `.01` repository/worktree (benches are peer worktrees)
- Read/write access to the bench's own files and `.core/work/` for machine-local notes
- Review-ledger MCP servers available for reviewer verdicts (see
  [Review Ledger Runbook](../../assurance/reviews/ledger-runbook/review-ledger-runbook.md))

---

## Layer 1 - Authoritative task tracking (`tasks.yaml`)

### What it is

`tasks.yaml` at the repository root is the tool-agnostic work queue. It records task
state, acceptance criteria, governing ADRs, branch, bench, and terminal provenance
fields. See [Task Queue Operations](task-queue-operations.md) for the schema and
lifecycle.

### How it is updated

- Only `.01` Lead-Engineer writes `tasks.yaml`.
- A bench lead signals a status change through `relay-pending.md` at the bench root.
- `.01` processes the relay and updates `tasks.yaml` during its next session/open
  cycle, or through the normal branch/PR flow.

---

## Layer 2 - Session-state note (`.core/work/session-state-<date>.md`)

### What it is

A per-session resume note written before switching tasks or ending a session. It is
machine-local and gitignored - it may contain local absolute paths and must **never**
be committed.

### File format

Use the Session State Schema in `.core/work/README.md`. The note must close with the
required `## Decision Ledger` block (ADR-0046):

1. Governing ADRs & release state (pre-release vs released per ADR-0035).
2. Authority order: ADR > ticket (AC-*) > ad-hoc plan; ADRs > synchronized spec >
   derived docs (ADR-0052).
3. Decisions + anchors: each decision-bearing change with its authorizing ADR(s);
   unanchored decisions must not persist.

```markdown
# Session State - YYYY-MM-DD

**Branch:** dev
**Active tasks:** AC-NNNN (status)
**Work done this session:** ...
**Blockers:** ...
**Next step:** ...

## Decision Ledger

1. **Governing ADRs & release state:** ...
2. **Authority order:** ADR > ticket (AC-*) > ad-hoc plan.
3. **Decisions + anchors:** ...
```

### Reading and writing

```bash
# Read the latest note at session open
ls -1 .core/work/session-state-*.md 2>/dev/null | sort | tail -1

# Verify the Decision Ledger block exists
grep -q '^## Decision Ledger' .core/work/session-state-$(date +%Y-%m-%d).md \
  || echo 'MISSING Decision Ledger'
```

---

## Layer 3 - Cross-bench relay (`relay-pending.md`)

A bench lead cannot write `tasks.yaml` or `.01` files directly. It writes a relay note
at the bench root (gitignored) requesting a status change, workbench request, or HIL
decision; `.01` processes it. See
[Task Queue Operations - Cross-Bench Relay](task-queue-operations.md#cross-bench-relay).

---

## Layer 4 - Review ledgers and reasoning logs

### Review ledgers

Reviewer verdicts and findings are logged through the review-ledger MCP servers:

- `review-ledger-security` -> `.core/review-ledger/security/`
- `review-ledger-reviews` -> `.core/review-ledger/reviews/`

Reviewers log findings/runs before issuing APPROVED WITH NOTES or BLOCKED verdicts.
See the [Review Ledger Runbook](../../assurance/reviews/ledger-runbook/review-ledger-runbook.md).

### Reasoning logs (optional, machine-local)

The runtime session logger writes to `_scratch/sessions/` (gitignored). These logs are
diagnostic aids, not governing records; see
[Session Reasoning Log](session-reasoning-log.md). Never commit `_scratch/` content.

---

## Full Manual Recovery Procedure

Use this when a previous session's context is lost and you need to continue work
without replaying the conversation:

1. **Read `tasks.yaml`**: identify `in_progress`, `branch_ready`, and blocked items.
2. **Read the newest `.core/work/session-state-<date>.md`**: note current focus,
   blockers, next step, and the Decision Ledger.
3. **Read `relay-pending.md`** (in active benches) for pending status/requests.
4. **Check git state**: `git status`, `git branch --show-current`, and `git worktree
   list`; confirm you are in the right bench and on the assigned branch.
5. **Query open review findings** via both review-ledger MCP paths.
6. **Continue through the standard workflow**: `.01` updates `tasks.yaml`; bench leads
   relay through `relay-pending.md`; no direct writes across bench boundaries.

---

## Validation

```bash
# Session-state note is ignored and present
git check-ignore -v .core/work/session-state-*.md

# Relay note path (bench-local) is ignored
git check-ignore -v relay-pending.md

# Review-ledger directories exist
ls -d .core/review-ledger/security .core/review-ledger/reviews
```

---

## Rollback

Session-state notes are disposable resume aids; delete or start a new dated note when
starting fresh. Never rewrite or delete durable ADRs, `tasks.yaml` history, review
ledgers, or committed artifacts as part of a session-state reset.

---

## Related

- [Session Continuity](session-continuity.md) - commit discipline and session-state guidance
- [Task Queue Operations](task-queue-operations.md) - task schema and lifecycle
- [Review Ledger Runbook](../../assurance/reviews/ledger-runbook/review-ledger-runbook.md)
- [Session Reasoning Log](session-reasoning-log.md)
- `.core/work/README.md` - Session State Schema and Decision Ledger
- [ADR-0046: Session State and Working-Files Contract](../../governance/decisions/adr-0046-session-state-working-files-contract.md)
