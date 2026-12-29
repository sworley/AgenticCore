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

### Step 2 - Land bench artifacts to dev (for benches being torn down)

`dev` is the integration + durability surface (ADR-0026) - bench artifacts land
there, not on `main`. `main` is touched only at a curated release cutover.

For each bench being decommissioned this session:

```sh
# a. Checkout tracked artifacts to dev (session-state notes are machine-local/gitignored)
git checkout dev
git checkout <bench-branch> -- mddocs/   # if any doc updates (plus tasks.yaml etc.)

# b. Commit
git add -A
git commit -m "docs: land tracked artifacts from <branch> [AC-NNNN]"
```

Session-state notes (`.core/work/session-state-*.md`) are **machine-local and
gitignored** - never commit them (they may contain local absolute paths). They are
not a bench artifact to land; only tracked artifacts move to `dev`.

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

```sh
git push origin dev
```

Requires HIL explicit approval before running.

### Step 8 - Clean build artifacts

```sh
rm -rf mddocs/book/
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
- [ ] All merged work pushed to `origin/dev`
- [ ] `mddocs/book/` removed
- [ ] `.tmp/` scratch space cleaned (obsolete items removed; durable / unknown preserved)

---

## Escalation

If any bench has uncommitted changes that cannot be cleanly committed:
1. Stage and commit what is complete
2. Move incomplete work to a new task in `tasks.yaml` with `status: in_progress`
3. Document the partial state in the session note
