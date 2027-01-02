---
document_type: procedure
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Wipe and reprovision a bench on context loss
---

# Procedure: Bench Recovery (Wipe and Reprovision)

**Category:** Platform & Developer Tooling
**Last Updated:** 2026-07-21
**Owner:** Platform Engineering

## Overview

Use this runbook when a bench's session context has been wiped, the bench worktree path
no longer exists, or the bench needs to be fully reprovisioned from scratch. The bench
registry (`bench-registry.yaml` in the collection root) and `tasks.yaml` are the recovery
specifications - they record bench assignments, roles, and task state.

This runbook covers four scenarios:

- **Scenario A** - session context was cleared but the worktree filesystem is intact
- **Scenario B** - both session context and the worktree were lost; full reprovision needed
- **Scenario C** - untracked files regenerating after deletion (active session write loop)
- **Scenario D** - dirty bench with merge conflicts or diverged branch

---

## Prerequisites

- Access to `<program>.01` (the lead bench; `.01` owns all worktree/branch actions)
- `git` available on the target machine
- OpenCode or Codex runtime installed (or whichever adapter the project uses)
- `provision-bench.sh` available at `mddocs/scripts/provision-bench.sh`
- Recovery source: the tracked repository files (`AGENT.md`, `PROCESS.md`,
  `opencode.json`, `.agents/`, `.core/`); `.01` owns bench recovery

---

## Scenario A - Session Context Cleared, Filesystem Intact

The worktree directory exists but session memory for the bench is gone.

### Steps

**1 - Identify the bench**

```bash
# From inside the bench worktree
git rev-parse --show-toplevel   # confirms the bench path
git branch --show-current       # confirms the branch
```

**2 - Re-register the ours merge driver**

The `merge.ours.driver` registration lives in `.git/config` and is lost when a new
worktree is created. Re-register before resuming work:

```bash
git config merge.ours.driver true
```

Without this, `.gitattributes` `merge=ours` entries are inactive and bench merges can
clobber `.01`'s files.

**3 - Verify the runtime adapter config**

OpenCode reads the committed `opencode.json` directly; Codex uses the generated
`.codex/config.toml` (gitignored, regenerated from `mcp/manifest.json`). If the
machine-local runtime adapter is missing, regenerate it from `.01` with
`bash mddocs/scripts/setup/tool-adapter.sh --tool <opencode|codex>` and verify the MCP
servers with `python3 mcp/mcp-config.py --check-servers`.

**4 - Update bench registry in .01**

Open a lead-engineer session in `.01` and confirm the bench entry in `bench-registry.yaml`
reflects the current role, branch, and assigned tasks.

**5 - Open a fresh session**

```bash
opencode
```

Verify the session picks up the correct project context.

---

## Scenario B - Full Reprovision (Worktree Lost)

Both the worktree and session context are gone. Reprovision from `.01`.

### Steps

**1 - Ensure .01 is clean and on the integration branch**

```bash
# From <program>.01 - the integration branch is dev in this framework repo
# (ADR-0026) or the adopter's chosen branch. A remote is optional.
git status   # must be clean
# If a remote is configured and HIL-approved: git pull --ff-only origin <integration-branch>
```

**2 - Confirm the bench number**

```bash
git worktree list
```

Choose the next available `NN` (e.g., `.02`, `.03`) not currently in use.

**3 - Re-provision through .01**

Run from `.01`; only `.01` Lead-Engineer creates worktrees/branches:

```bash
# Recommended: provision-bench.sh creates the worktree, branch, assignment, and
# generated bench AGENT.md + AGENTS.md overlays; it branches from the current .01 HEAD.
bash mddocs/scripts/provision-bench.sh \
  --bench 02 --ticket AC-NNNN --type feat --slug <slug> \
  --task "Recovered bench work"
```

The retired Pattern W path is legacy-only; new work uses Pattern A (`.02+`) or
Pattern H (`.00`, never reprovisioned). Do not delete or reattach `.00`.

**4 - Sync the runtime adapter if needed**

The new worktree carries the tracked adapter files. If a machine-local config is
missing, run `bash mddocs/scripts/setup/tool-adapter.sh --tool <opencode|codex>`
from `.01` for the new bench and verify MCP servers with
`python3 mcp/mcp-config.py --check-servers`.

**5 - Re-register the merge driver**

```bash
git config merge.ours.driver true
```

**6 - Update tasks.yaml in .01**

Open a lead-engineer session in `.01` and update any in-progress tasks that were
assigned to the lost bench. Either re-assign them to the new bench number or reset
them to `ready` if they need to restart.

**7 - Update bench-registry.yaml in .01**

Add or update the entry for the new bench number, recording role, branch, and tasks.

**8 - Verify**

```bash
git worktree list
opencode   # open a session and verify MCP servers connect
```

---

## Scenario C - Untracked Files Regenerating After Deletion

Untracked files in a bench worktree are deleted but reappear moments later with a
single-line stub header (e.g. `# Runbook: Some Title`).

### Symptoms

- `rm <file>` reports success but the file reappears within seconds
- The regenerated file contains only a 1-line stub header - not real content
- The file was never committed on any branch (`git ls-files` returns nothing)
- `git log --all -- <path>` shows no history

### Root Cause

An active session in the same bench is mid-loop and recreating the file via Write tool
calls. The session wrote the stub as a placeholder, was interrupted or the file was
deleted externally, and continues recreating it on each tool call. The file is not
coming from git - it has no tracked state.

### Resolution

1. **Stop the active bench session** - close or interrupt the opencode session running
   in the affected bench (Ctrl+C or close the window)
2. **Delete the files** - with the session stopped, `rm` will stick:
   ```bash
   rm /absolute/path/to/bench/stubfile.md
   ```
3. **Verify** - confirm the file is gone and does not regenerate after 30 seconds

If stopping the session is not possible, worktree teardown and recreate is the definitive
fix. Since the files were never committed, a clean worktree will not contain them. See
Scenario B for the full reprovision sequence.

**mdbook serve as alternate cause:** If `mdbook serve` is running and `SUMMARY.md`
references files absent from disk, mdbook auto-creates 1-line stubs. Stop `mdbook serve`
before any git clean or branch operation. Never run `mdbook serve` while performing branch
switches.

---

## Scenario D - Dirty Bench (Merge Conflicts or Diverged Branch)

The bench branch has diverged from the integration branch or has merge conflicts.

**Only `.01` Lead-Engineer performs branch reconciliation, rebase, reset, or
worktree administration (ADR-0050/ADR-0051).** A bench lead reports the conflict and
yields; it must not run rebase/reset/branch deletion in the worktree.

### Steps for `.01` Lead-Engineer (with HIL direction)

**1 - Assess the state**

```bash
git status
INTEGRATION_BRANCH=dev   # or the adopter's integration branch
git -C <bench-dir> log --oneline "${INTEGRATION_BRANCH}..HEAD"
git -C <bench-dir> log --oneline "HEAD..${INTEGRATION_BRANCH}"
```

**2 - Preserve work-in-progress before reconciliation**

```bash
git -C <bench-dir> stash push -m "WIP before recovery $(date +%Y-%m-%d)"
```

**3 - Reconcile under HIL direction**

Use the repository's approved integration flow (ADR-0051). If the branch must be
reconciled, prefer merge under HIL direction; never rewrite shared history, and never
delete the durable bench branch unless the HIL explicitly retires it. `.01` owns any
rebase/reset/branch operation.

**4 - Restore stashed work if needed**

```bash
git -C <bench-dir> stash pop
```

**5 - Update tasks.yaml** to reflect the branch/reset state if applicable.

---

## Validation

```bash
# Confirm worktree list is accurate
git worktree list

# Confirm branch is on the expected feature branch
git branch --show-current

# Confirm MCP servers start (manifest-driven; OpenCode reads opencode.json,
# Codex reads generated .codex/config.toml)
python3 mcp/mcp-config.py --check-servers

# Confirm merge driver is registered
git config merge.ours.driver
```

---

## Rollback

This runbook creates new files and worktrees; it does not modify existing state in `.01`.
If the reprovision is incorrect:

1. Remove the incorrect worktree (requires HIL authorization per PROCESS.md and the
   `locked` check):
   ```bash
   git worktree remove ../<program>.NN
   ```
2. Retain the branch (ADR-0051). Retire it only on explicit HIL direction:
   ```bash
   # Do NOT delete the branch as part of rollback/teardown.
   # If HIL explicitly retires it: git branch -d feat/AC-NNNN-<slug>
   ```
3. Re-run from Step 3 with corrected parameters.

---

## Related

- [ADR-0050: Harness Command Structure, Workbench Authority, and Agent Persona Model](../../governance/decisions/adr-0050-harness-command-structure-workbench-authority.md)
- [ADR-0051: Workbench Provisioning, Branch Retention, and Git Reconciliation](../../governance/decisions/adr-0051-workbench-provisioning-branch-retention-git-reconciliation.md)
- [Provision Worker Bench](../../architecture/system/provision-worker-bench.md) - first-time bench creation
- [Configure Agent Namespace](configure-agents.md) - agent namespace setup
- [Bench Registry](../../architecture/system/bench-registry.md) - bench tracking and registration
- `bench-registry.yaml` (repository root) - live bench state
- `tasks.yaml` (repository root) - task queue and bench assignments
