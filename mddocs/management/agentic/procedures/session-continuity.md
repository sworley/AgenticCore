---
document_type: procedure
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Maintain session continuity and end-of-focus memory writes
---

# Procedure: Session Continuity - Commit Discipline and End-of-Focus Memory Write

**Category:** Platform & Developer Tooling
**Last Updated:** 2026-12-31
**Owner:** baseline-steward (`.01`)

**Companion script:** `mddocs/scripts/check-worktree-hygiene.sh` (check-mode only -
audits worktree state, no changes)

## Overview

This runbook documents two session continuity practices:

| Practice | Mechanism | What it preserves |
|----------|-----------|-------------------|
| Commit early, commit often | Stop hook + behavioral rule | File state across any interruption |
| End-of-focus memory write | `.core/work/session-state-<date>.md` (ADR-0046) | Task context across session boundaries |

Session-state notes are **machine-local resume aids** - gitignored and never
committed. The durable decision record is the ADRs, tickets, and git history
(ADR-0045/ADR-0046).

---

## Prerequisites

- Access to the `.01` repository/worktree (benches are peer worktrees)
- Hook scripts present under `.core/hooks/`
- Python 3 in `PATH` (required by the hook scripts)
- The committed hook settings template is `.core/bootstrap/settings.local.json.template`;
  the live machine-local settings file is a copy in the runtime's settings location

---

## Practice 1 - Commit Early, Commit Often

### What it means

Agents commit after each **discrete unit of work** - a completed subtask, a generated
artifact that is ready, a decision that landed in a file. Changes are not accumulated
across multiple subtasks before committing.

A "unit of work" is anything describable in a one-line commit subject. Every commit
and push remains subject to the HIL acceptance gate.

### Automated enforcement - Stop hook

`.core/hooks/session-close-reminder.py` fires at the end of every agent turn. It:

1. Runs `git worktree list --porcelain` to enumerate all worktrees.
2. Checks `git status --short` in each worktree.
3. Warns on stderr if any worktree has uncommitted changes (or a non-empty scratch area).
4. Is silent when all worktrees are clean; it is informational and exits `0`.

The hook is registered through the hook settings template
`.core/bootstrap/settings.local.json.template` (event key `session-close`). The
committed template is the source of truth for hook wiring.

### Companion script - manual check

```bash
mddocs/scripts/check-worktree-hygiene.sh
```

Exits `0` if all worktrees are clean. Exits `1` if any have uncommitted changes and
prints a list of dirty worktrees with their `git status --short` output.

```bash
# Run audit
mddocs/scripts/check-worktree-hygiene.sh

# Expected output when clean:
# (no output, exit 0)

# Expected output when dirty:
# DIRTY: /path/to/<program>.02
#   M  mddocs/management/agentic/procedures/new-procedure.md
```

---

## Practice 2 - End-of-Focus Memory Write

### What it means

Before switching tasks or ending a session, write a brief session-state note capturing
the current state. This ensures the next session (or a session after an interruption)
can reconstruct what was in progress without replaying the full conversation history.

### When to write

- Before switching from one ticket to another
- At session close (session-close checklist Step 6)
- After a decision lands that affects the next work item

### File location

```
.core/work/session-state-<YYYY-MM-DD>.md
```

`.core/work/session-state-*.md` is machine-local and gitignored - **never commit it**
(may contain local absolute paths). See `.core/work/README.md` for the full Session
State Schema and ADR-0046 for the contract.

### Minimum content

```markdown
# Session State - YYYY-MM-DD

**Branch:** <integration-branch>
**Active tasks:** AC-NNNN (status)
**Work done this session:** ...
**Blockers:** ...
**Next step:** ...

## Decision Ledger

1. **Governing ADRs & release state:** for each governing ADR, record pre-release
   (not on `main`; correctable in place per ADR-0035 D1) or released (on `main`;
   supersede only per ADR-0035 D3).
2. **Authority order:** ADR > ticket (AC-*) > ad-hoc plan; ADRs > synchronized
   `mddocs/AGENTICCORE_SPEC.md` > derived docs (ADR-0052).
3. **Decisions + anchors:** each decision-bearing change with the ADR(s) that
   authorize it; `UNANCHORED` decisions require a new/corrected ADR or must not
   persist.
```

The note may also reference `tasks.yaml`, branch state, and relay notes. It must close
with the `## Decision Ledger` block (grep check in the session-close checklist).

---

## Validation

```bash
# Confirm the Stop hook exists in the tracked hook source
ls -la .core/hooks/session-close-reminder.py

# Confirm the hook wiring template is present
ls -la .core/bootstrap/settings.local.json.template

# Confirm the companion script exists and is executable
ls -la mddocs/scripts/check-worktree-hygiene.sh

# Run companion script
mddocs/scripts/check-worktree-hygiene.sh

# Confirm the hook-wiring check passes
python3 .core/scripts/check-hook-wiring.py

# Confirm the session-state note is machine-local/gitignored
git check-ignore -v .core/work/session-state-$(date +%Y-%m-%d).md
```

Expected: hook source/template/script exist; companion script exits 0 when clean; hook
wiring check passes; the session-state path is ignored by git.

---

## Rollback

To disable the Stop hook without removing it from the tracked source, edit the
machine-local settings copy (derived from `.core/bootstrap/settings.local.json.template`)
and remove the `session-close` hook entry, then restart the runtime session. Do not
modify the committed template during rollback.

To restore, copy the committed template to the machine-local settings location again.
If a git hook or runtime hook misbehaves, follow
[Hook Rollback](hook-rollback.md) and [ADR-0010](../../../adr/adr-0010-hook-rollback-strategy.md).

---

## Related

- [Agent Session Tracking](agent-session-tracking.md) - session state and review ledgers
- `.core/hooks/session-close-reminder.py` - Stop hook implementation
- `mddocs/scripts/check-worktree-hygiene.sh` - companion audit script
- `.core/bootstrap/settings.local.json.template` - hook registration template
- `.core/work/README.md` - Session State Schema and Decision Ledger
- [ADR-0046: Session State and Working-Files Contract](../../governance/decisions/adr-0046-session-state-working-files-contract.md)
