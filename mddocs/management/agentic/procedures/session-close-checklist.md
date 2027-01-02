---
document_type: procedure
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Session-close checklist - deterministic harness machinery
---

# Session Close Checklist

**Trigger:** End of every agentic session, or before switching focus to a different task.

**Agent:** lead-engineer (`.01`)
**Estimated time:** 5-10 minutes

---

## Procedure

### Step 1 - Verify all benches are clean

```sh
./mddocs/scripts/check-worktree-hygiene.sh
```

Or manually:
```sh
git worktree list --porcelain | grep "worktree" | awk '{print $2}' | \
  while read p; do
    status=$(git -C "$p" status --short 2>/dev/null)
    [ -n "$status" ] && echo "DIRTY: $p" && echo "$status"
  done
```

**All benches must be clean before proceeding.**

### Step 2 - Reconcile bench artifacts through .01 (for benches being torn down)

`dev` is the integration + durability surface (ADR-0026) and is PR-only (ADR-0036).
Bench artifacts do not land by committing or pushing directly to `dev`; `.01`
Lead-Engineer reconciles retained branches and integrates useful work through the
normal HIL-owned pull-request flow (ADR-0051). `main` is touched only at a curated
release cutover.

For each bench being decommissioned this session:

- Confirm all tracked artifacts are committed on the bench branch.
- Have `.01` Lead-Engineer record the branch in the integration/PR flow under HIL
  direction. Do not delete the branch as part of teardown; it remains durable unless
  the HIL explicitly retires it (ADR-0051).
- Session-state notes (`.core/work/session-state-*.md`) are **machine-local and
  gitignored** - never commit them (they may contain local absolute paths). They are
  not a bench artifact to land; only tracked artifacts move through the PR flow.

### Step 3 - Update running release notes draft

Append notable changes this session to `mddocs/management/delivery/releases/UNRELEASED.md`
(the committed running draft; create if absent). The running draft is not tied to a fixed
version at session close - the release itself determines the version number at cut time
(ADR-0039). Use plain bullet entries grouped by tier:

```markdown
- [feat] short description (AC-NNNN / ADR-NNNN)
- [docs] short description (AC-NNNN)
- [fix] short description (AC-NNNN)
```

Significant = new agent, new invariant, changed guardrail, new ADR.
Routine = doc fix, runbook update, checklist addition, gap closure.
Patch = typo, broken link, formatting - include only if worth noting.

### Step 4 - Verify tasks.yaml

- Confirm each ticket whose final PR landed this session already carries
  `status: merged`, `merged_to: dev`, and `completed_at` - recorded in that same
  final PR (AC-0039). Do **not** create a separate bookkeeping PR solely to flip
  `merged`.
- Correct any late state or add ad-hoc tickets through the normal branch/PR flow;
  mark completed non-PR exceptions as `merged` or `closed`.
- Update `updated` fields and add `completed_at` for any ticket finalized outside
  its normal final PR.

### Step 5 - Sweep open out-of-scope reviewer notes

Review open note-severity findings in the review and security ledgers. Each note
either:
- becomes a backlog ticket in `tasks.yaml` - the finding cites the new ticket's
  AC-ID, and the ticket cites the finding's SF-/RF-ID (cross-referenced both ways), or
- is consciously accepted (rationale recorded on the finding).

Do not let out-of-scope reviewer observations leak past session close unresolved.

### Step 6 - Write session memory note

Create `.core/work/session-state-$(date +%Y-%m-%d).md` if it doesn't exist:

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

The note must close with the **Decision Ledger** block
(`.core/work/README.md` Session State Schema): governing ADRs & release state
(pre-release vs released per ADR-0035), authority order, and decisions + anchors
with the ADR authorizing each decision-bearing change. Verify the block exists:

```sh
grep -q '^## Decision Ledger' .core/work/session-state-$(date +%Y-%m-%d).md \
  || echo 'MISSING Decision Ledger'
```

The session-state note is **machine-local and gitignored** (`.core/work/session-state-*.md`
in `.gitignore` - never commit it). Do **not** `git add` it. Commit only tracked
close-out changes (e.g. `tasks.yaml`) through the normal branch/PR flow.

### Step 7 - Push to remote

A remote is optional and HIL-decided (ADR-0051). If a remote is configured, push the
confirmed **feature branch** only, with explicit HIL approval before running; the HIL
owns the PR and merges it to `dev`/`main` (ADR-0036):

```sh
git push origin <feature-branch>
```

Never push directly to `dev` or `main`. When no remote is configured, record the local
branch state and surface it to the HIL.

### Step 8 - Clean build artifacts

```sh
cd mddocs && mdbook clean
```

### Step 9 - Clean scratch space (.tmp)

Scratch space is transient and is scrubbed at session close (ADR-0045 D13).
`.tmp` is `<workspace-root>/.tmp/`; there is no `.tmp` outside the workspace root.

**First run only (baseline):** after adopting ADR-0045, verify `.tmp` is empty or
audit its contents before trusting it. Any durable / backup / worktree material
found in `.tmp` must be migrated to a tracked home or a workbench before it is
treated as disposable. Do **not** `rm -rf` unknown or durable content.

**Each close:** list the contents of `.tmp`, then remove only identified obsolete
scratch items, preserving `.tmp/README.md` (the tracked guide), unknown /
unregistered paths, and work needed next session.

```sh
ls -A ./.tmp/    # preview; remove only identified obsolete scratch items
```

Never blanket `rm -rf .tmp/*` - it can remove durable / unknown content or a
linked worktree (ADR-0045 D10/D12).

---

## Verification

Session close is complete when:
- [ ] All bench `git status` outputs are clean
- [ ] `mddocs/management/delivery/releases/UNRELEASED.md` updated with notable changes this session
- [ ] `tasks.yaml` reflects end-of-session state (merged tickets finalized in their final PR; late corrections via normal PR flow)
- [ ] Open out-of-scope reviewer notes swept into tickets or consciously accepted
- [ ] Session memory note written (machine-local, gitignored - not committed) and closes with a `## Decision Ledger` block (grep check in Step 6)
- [ ] Confirmed feature-branch work pushed when a remote is configured and HIL-approved; no direct push to `dev`/`main`; merged work landed via HIL-owned PR
- [ ] Bench branches retained on teardown unless the HIL explicitly retires them
- [ ] `mddocs/book/` removed with `mdbook clean`
- [ ] `.tmp/` scratch space cleaned (obsolete items removed; durable / unknown preserved)

---

## Escalation

If any bench has uncommitted changes that cannot be cleanly committed:
1. Stage and commit what is complete
2. Move incomplete work to a new task in `tasks.yaml` with `status: in_progress`
3. Document the partial state in the session note
