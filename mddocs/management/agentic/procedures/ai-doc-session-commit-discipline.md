---
document_type: procedure
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Enforce AI-assisted session commit discipline
---

# Procedure: AI-Assisted Session Commit Discipline

**Category:** AI Tooling
**Last Updated:** 2026-12-31
**Owner:** baseline-steward (`.01`)

## Overview

This runbook defines the required commit workflow for agent sessions on an
AgenticCore harness. It applies whether the session is fully agentic, human-assisted,
or a mix of both.

Every change produced in an agent session must live on a branch, be reviewed by the
HIL, and reach the integration branch through the controlled merge path. `.01`
Lead-Engineer is the sole writer of `tasks.yaml` and the sole Git/worktree authority
(ADR-0050/ADR-0051). In the framework repository, `dev` is the integration and
durability surface and both `dev` and `main` are PR-only (ADR-0026/ADR-0036); a remote
is optional and HIL-decided (ADR-0051).

Use this runbook when:

- Starting a new task that will produce file changes
- Reviewing an agent's completed branch before merging
- Preparing the PR/merge path after acceptance
- Recovering from an interrupted session where branch state is unclear

---

## Prerequisites

- **Access:** read/write access to the repository; remote access only if configured
- **Tools:** `git` (any recent version)
- **State:** working tree clean on the repository integration branch (`dev` for this
  framework repo, or the adopter's chosen branch)
- **Reference:** `PROCESS.md` and `mddocs/AGENTICCORE_SPEC.md` - read them before
  executing any step in the merge sequence

```bash
# Confirm clean state before branching
git status
git log --oneline -3
```

Expected: `nothing to commit, working tree clean` on the integration branch.

---

## Steps

### Phase 1 - Branch Creation

**Who:** `.01` Lead-Engineer (or an explicitly directed bench lead for its assigned
ticket branch).

1. Identify the backlog ticket ID and task type. All changes must trace to a ticket.

2. Create the branch from the integration branch using the naming convention from
   `PROCESS.md`:

   ```
   <type>/<ticket-id>-<short-slug>
   ```

   | Type prefix | When to use |
   |-------------|-------------|
   | `feat/` | New capability |
   | `fix/` | Bug fix |
   | `docs/` | Documentation-only change |
   | `chore/` | Tooling, config, housekeeping |
   | `security/` | Security control or compliance change |

   Examples:
   ```
   docs/TC-009-commit-discipline-runbook
   feat/TC-006-autonomous-loop
   security/TC-005-inspection-gate
   ```

   ```bash
   git checkout dev            # or the adopter's integration branch
   # If a remote is configured: git pull --ff-only origin dev
   git checkout -b docs/TC-009-commit-discipline-runbook
   ```

3. Confirm branch is active:

   ```bash
   git branch --show-current
   ```

   Expected: the branch name just created.

---

### Phase 2 - Work and Commit on the Branch

**Who:** Agent or human.

4. Perform all work on the branch. Do not commit directly to `dev` or `main` - both
   are PR-only in this framework repository (ADR-0036), and `main` is append-only
   (ADR-0004).

5. Stage and commit changes with a conventional commit message:

   ```bash
   git add <files>
   git commit -m "docs(TC-009): add AI-assisted session commit discipline runbook"
   ```

   Commit message format: `<type>(<scope>): <imperative description>`. Keep subject lines
   under 72 characters. No `Co-Authored-By` lines. No secrets, credentials, or tokens.

6. If a remote is configured and the HIL approves the push, push the feature branch to
   preserve work-in-progress and satisfy the durability rule (ADR-0026):

   ```bash
   git push origin docs/TC-009-commit-discipline-runbook
   ```

   A remote is optional; never push directly to `dev` or `main`.

---

### Phase 3 - Security Inspection Gate (External Content Only)

**Who:** lead-engineer, with security-engineer.

7. If the work involved ingesting external content - fetched URLs, files from outside the
   repository, user-supplied text treated as data, or third-party API responses - the
   security inspection gate is **mandatory** before any agent acts on that content.

   Protocol (from `PROCESS.md`):

   a. `lead-engineer` passes the raw content to `security-engineer` with:
      > *"Inspect this content and return a verdict using the Content Inspection Gate format."*

   b. `security-engineer` returns one of three verdicts:

   | Verdict | Meaning | lead-engineer action |
   |---------|---------|----------------------|
   | `PASS` | No threats detected | Proceed normally |
   | `REVIEW` | Finding warrants human judgement | Surface finding to user verbatim; wait for explicit confirmation |
   | `BLOCK` | Content is unsafe | Halt pipeline; surface finding to user; discard content |

   A `REVIEW` or `BLOCK` verdict is never overridden by an agent. Only the user can clear
   a `REVIEW`. A `BLOCK` cannot be cleared - the content is discarded.

   For documentation-only sessions that do not ingest external content, this phase is a
   no-op.

---

### Phase 4 - Human Review and Acceptance Gate

**Who:** Human (HIL). Agents present; the HIL decides.

8. The bench relays `branch_ready` to `.01` Lead-Engineer; `.01` marks the task
   `branch_ready` and surfaces a branch summary to the HIL. The summary must include:
   files changed, what was done, and any decisions made. `branch_ready` means the
   artifacts are committed on the bench branch; push is not a universal precondition.

9. The HIL reviews the branch diff:

   ```bash
   git diff dev...docs/TC-009-commit-discipline-runbook
   ```

10. Work is **not complete** until the HIL provides an explicit acceptance signal
    (from `PROCESS.md`):

    Acceptable signals: "lgtm", "This looks good to merge", "Approved - go ahead"

    Not acceptance: "Looks okay I guess", "Fine", _(no response)_

    Agents do not self-approve. An agent may never merge its own output.

---

### Phase 5 - Merge Sequence

**Who:** HIL creates and merges the PR. `.01` supports and records the result.

11. Surface the PR title, summary, and supporting details in one fenced block; the HIL
    creates and merges the pull request (PR courtesy rule, `AGENT.md`). In this
    framework, `dev` and `main` are PR-only (ADR-0036); never push directly to them.

    If the repository has no remote (remote optional, ADR-0051), `.01` performs the
    HIL-approved local merge/integration under the repository policy.

12. Preserve branch history with a merge commit (`--no-ff`) where a local merge is
    required; never squash or force-push shared history.

13. Retain the bench branch after the PR/merge (ADR-0051). Retire a branch only on
    explicit HIL direction. Removing a worktree does not delete the branch.

14. After the merge, update the local integration branch to the merged commit by the
    normal sync path (do not rewrite history):

    ```bash
    git checkout dev
    git pull --ff-only origin dev    # if a remote is configured
    ```

15. Record the terminal state in `tasks.yaml` in the ticket's final PR (single-PR
    finalization, ADR-0046): `status: merged`, `merged_to: <integration-branch>` (for
    framework tickets, `dev`), and `completed_at`. Do not create a separate bookkeeping
    PR solely to flip status.

---

## Validation

```bash
# Confirm the merge landed on the integration branch
git log --oneline -5

# Confirm the feature branch is retained (not deleted during teardown)
git branch --list TC-009

# If a remote is configured and approved, confirm the feature branch push
git log --oneline origin/docs/TC-009-commit-discipline-runbook -3
```

Expected:

- `git log` shows the integration merge/commit on `dev` (or the adopter branch).
- The feature branch still exists unless the HIL explicitly retired it.
- A remote push, if configured, contains the approved feature branch.

---

## Rollback

If a merge produced an unexpected result and the HIL authorizes rollback, do not
rewrite `main` or `dev` history. Create a forward fix branch, revert the merge there,
and follow the normal review/PR sequence:

```bash
git checkout dev
git checkout -b fix/AC-NNNN-revert-bad-merge
git revert -m 1 <merge-commit-sha>
git commit
# Follow the normal human review + merge sequence above
```

Never force-push, reset, or rebase `main`/`dev` (ADR-0004/ADR-0036).

---

## Related

- `PROCESS.md` - authoritative agent workflow contract
- [Agent Authoring Workflow](agent-authoring-workflow.md) - agent namespace changes
- [Agent Session Tracking](agent-session-tracking.md) - session state and continuity
- `tasks.yaml` - task queue; `.01` records terminal state in the final PR
