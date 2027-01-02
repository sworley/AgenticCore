---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Reference
purpose: Worked example of a complete worker-bench session
---

# Example: Bench Session Walkthrough

**Scenario:** A specialist agent opens on worker bench `.02`, does a focused unit of
work, and closes cleanly. Shows a well-run bench session from open to close under the
current model (ADR-0050/ADR-0051/ADR-0052).

---

## Opening the Session

The HIL opens a runtime session in the `.02` worktree directory. The bench has a
generated `AGENT.md` overlay (assignment + bench context) while `.01` Lead-Engineer
owns the branch/worktree. The agent reads its assignment and orients:

```
TICKET: AC-NNNN
BRANCH: feat/AC-NNNN-short-slug
PATTERN: A
TASK: Add a CI workflow for mdBook validation
```

The agent confirms orientation to the HIL:

> "On bench `.02`, branch `feat/AC-NNNN-short-slug`. Task is AC-NNNN - add the CI
> workflow for mdBook validation. Starting with a read of `mddocs/book.toml` and the
> build procedure."

---

## Orienting in the Bench

Before writing anything, the agent reads relevant context:

```
Read: mddocs/book.toml
Read: mddocs/nav.yaml
Read: .gitignore
Read: mddocs/management/agentic/procedures/build-publish-mddocs.md
Read: .core/agents/_context.md
Read: mddocs/AGENTICCORE_SPEC.md
```

The agent confirms:
- Build command: `mdbook build mddocs/`
- `SUMMARY.md` is generated from `nav.yaml` with `generate-summary.py`
- CI validation runs in `.github/workflows/ci.yml` (mdbook build, link check,
  metadata reconcile, privacy, tests)
- The agent must delegate specialist work and load matching skills before task work
  (ADR-0053)

---

## Doing the Work

The agent proposes the workflow change to the HIL before writing:

> "Planning a workflow update: run mdbook build plus the link/metadata checks on pull
> requests and push to `main`. Proceed?"

HIL: *"Yes."*

The agent writes the workflow file, then validates locally:

```sh
mdbook build mddocs/
echo "Exit: $?"   # -> Exit: 0
python3 mddocs/scripts/generate-summary.py --check
```

---

## Committing

The agent presents a staged diff summary before committing:

> "Staged: `.github/workflows/ci.yml` (updated). Adds mdBook/link/metadata checks.
> No other files changed. Commit?"

HIL: *"lgtm"*

```sh
git add .github/workflows/ci.yml
git commit -m "ci: add mdBook validation workflow [AC-NNNN]"
# -> [feat/AC-NNNN-short-slug a3f9c12] ci: add mdBook validation workflow [AC-NNNN]
```

Every commit remains subject to the HIL acceptance gate; no direct push to `dev` or
`main` (PR-only, ADR-0036).

---

## Closing the Session

Before ending, the agent runs the session-close steps:

**Step 1 - Verify bench is clean:**

```sh
git status
# -> nothing to commit, working tree clean
```

**Step 2 - Write the bench-local relay note** (gitignored - not committed):

```markdown
## Relay pending - YYYY-MM-DD

**Destination:** .01 / lead-engineer
**Task:** AC-NNNN
**Request:** Update status to branch_ready
**Branch:** feat/AC-NNNN-short-slug
**SHA:** a3f9c12
**Detail:** CI workflow written and validated locally. All acceptance criteria met.
```

`relay-pending.md` is bench-local and gitignored; never commit it (ADR-0046).

**Step 3 - Confirm to HIL:**

> "Bench `.02` is clean. Relay note written for `.01` Lead-Engineer. Work is complete -
> CI workflow committed at `a3f9c12`. Nothing left in this session."

`.01` Lead-Engineer processes the relay, updates `tasks.yaml`, and surfaces the branch
to the HIL for review. If a remote is configured and the HIL approves, `.01` pushes the
feature branch; the HIL creates/merges the PR. Worktree teardown requires HIL
authorization and leaves the bench branch durable (ADR-0051).

---

## Key Points

- Agent reads context before writing - `book.toml`, the procedure, `.gitignore`,
  `AGENTICCORE_SPEC.md`
- Agent proposes structure and waits for HIL confirmation before writing
- Agent presents a diff summary and waits for explicit LGTM before committing
- Relay note is bench-local/gitignored - never committed; it is not a tracked artifact
- Bench is verified clean before the session ends
- The bench lead orchestrates its own AgenticTeam but does not create benches or
  administer Git; `.01` owns branch retention/reconciliation and the HIL owns PRs/pushes
