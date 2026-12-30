---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Architecture
purpose: Provision an ephemeral worker bench
---

# Provision Worker Bench

**Purpose:** Provision an ephemeral worker bench (`.02`+) for a specific ticket.

**Agent:** lead-engineer (`.01`)
**Script:** `mddocs/scripts/provision-bench.sh`
**Requires:** HIL confirmation of bench number and ticket assignment

---

## Prerequisites

- `git worktree` available (git >= 2.5)
- Parent directory exists for the worktree
- Ticket ID assigned (`tasks.yaml` entry with `status: ready`)
- HIL has confirmed bench number (e.g., `.02`)

---

## Procedure

### Step 1 - Determine bench number and branch name

Bench numbers are sequential. Check existing benches:
```sh
git worktree list
```

Pick the next available number (e.g., `.03` if `.02` is in use).

Branch name follows convention: `<type>/<ticket-id>-<short-slug>`

Example: `feat/TC-004-add-ci-pipeline`

### Step 2 - Provision the worktree

```sh
PROJECT="AgenticCore"
BENCH_NUM="02"
BRANCH="feat/TC-004-add-ci-pipeline"
PARENT="$(dirname $(git worktree list | head -1 | awk '{print $1}'))"
BENCH_DIR="${PARENT}/${PROJECT}.${BENCH_NUM}"

git worktree add "$BENCH_DIR" -b "$BRANCH"
echo "Bench provisioned at: $BENCH_DIR"
echo "Branch: $BRANCH"
```

Or use the script (recommended):
```sh
# Pattern A bench (framework or project work):
./mddocs/scripts/provision-bench.sh \
  --bench 02 --ticket TC-004 --type feat --slug add-ci-pipeline \
  --task "Brief description of the task"

# Pattern W bench (customer/project-scoped work - attendant bench-lead):
./mddocs/scripts/provision-bench.sh \
  --bench 02 --ticket TC-004 --type feat --slug add-ci-pipeline \
  --pattern w \
  --task "Brief description of the task"
```

**Pattern W provisioning notes:**
- Use `--pattern w` for customer/project-scoped work benches where the attendant agent is the bench-lead
- Pattern W selects the `.agents/bootstrap/bench-AGENT.md.pattern-w` template
- Pattern W commits AGENT.md to the bench branch immediately after generation (no skip-worktree)
- Pattern W bench branches do NOT merge AGENT.md back to main; teardown cherry-picks only tracked artifacts (e.g. `mddocs/`); session-state notes are machine-local and gitignored (never commit)
- Pattern A behavior (skip-worktree, AGENT.md not committed) is unchanged

The script handles Steps 3 and part of Step 4 automatically - see below.

### Pattern H - provisioning the `.00` HIL worktree

```sh
./mddocs/scripts/provision-bench.sh --pattern h
```

`--bench`, `--ticket`, `--type`, and `--slug` are not required for `--pattern h` - the
bench number and branch are fixed:

- Bench number: `00`
- Branch: `workspace/owner` (created with `-b` if it does not already exist; reused if
  a `workspace/owner` branch is already present - e.g. after a prior `.00` teardown)

The `.00` worktree is created as a **sibling of the management plane** in the same
parent directory: `provision-bench.sh` strips the trailing `.NN` suffix from the repo
root (`.01`) to derive the base name, then appends `.00` - so a management plane at
`AgenticCore.v0.02.01` provisions `.00` at `AgenticCore.v0.02.00` (and `.02`+ workers
the same way).

Pattern H materializes two overlay files in the new `.00` worktree, both tracked but
excluded from `git status` via `update-index --skip-worktree` (same mechanism as
Pattern A's `AGENT.md`):

- **`AGENT.md`** - generated from `.agents/bootstrap/bench-AGENT.md.pattern-h`
  (the hil-assistant persona; header comment line stripped, no other placeholders to
  substitute)
- **`opencode.json`** - the canonical `opencode.json` piped through
  `jq '.default_agent = "hil-assistant"'`. This preserves every other field -
  permission block, MCP wiring, the `hil-assistant` agent's `approve_finding_update`
  grant - and changes only `default_agent`.

Before overwriting, Pattern H saves restricted original copies
(`AGENT.md.orig`, `opencode.json.orig`; mode 600) and a SHA256 journal
(`SHA256SUMS`; mode 600) under the gitignored `.bench/overlay-backup/` (mode 700)
in `.00`, recording original and overlaid hashes for both files.

`jq` is required for `--pattern h`; the script exits with an error if it is not on `PATH`.

`.bench/assignment.md` is still written to disk (gitignored, not committed) for `.00`,
with `PATTERN: H`.

After provisioning, register `.00` in `bench-registry.yaml` with **`locked: true`** -
the script's next-steps output reminds the operator of this. `.00` and `.01` are never
torn down (see [Bench Model](../bench/bench-model.md)); `locked: true` is the
signal that blocks any accidental `git worktree remove`.

**Adoption-time provisioning:** a fresh adoption (`adopt.sh`) provisions `.00` as a
post-export Step 9 (runs `provision-bench.sh --pattern h` after the repo/initial commit
exists and adds the `.00` `bench-registry.yaml` entry with `locked: true` and the real
created date). For an existing/partial tree without `.00`, absence is an advisory
surfaced to the HIL; provisioning is an explicit HIL action (or explicit per-action HIL
direction), **never** an agent auto-provision rule (Invariant 7). After `.00` exists it
is HIL-owned and never reprovisioned - use the
[in-place overlay refresh](#in-place-00-overlay-refresh) if `.01` config changes.

### Step 3 - Bench files (automatic)

`provision-bench.sh` creates two bench-identity files automatically:

**`.bench/assignment.md`** - written to disk (gitignored, regenerable), NOT committed;
provenance in `bench-registry.yaml`:
```markdown
# Bench Assignment

**TICKET:** TC-004
**BRANCH:** feat/TC-004-add-ci-pipeline
**PATTERN:** A
**TASK:** Brief description of the task
```
This file is written to disk in the bench worktree immediately after worktree creation.
It is a disk-local, gitignored convenience file read by the attendant/tools inside this
live worktree; it is never staged or committed. The canonical, durable, queryable
per-bench provenance record is `bench-registry.yaml` (ADR-0012 amendment, TC-056).

**`AGENT.md`** - tool-specific, generated, not committed:
Generated by substituting the assignment fields into the appropriate pattern template
(`.agents/bootstrap/bench-AGENT.md.pattern-a-framework` or
`.agents/bootstrap/bench-AGENT.md.pattern-a-project` for Pattern A benches;
`.agents/bootstrap/bench-AGENT.md.pattern-w` for Pattern W benches;
`.agents/bootstrap/bench-AGENT.md.pattern-h` for the Pattern H `.00` worktree).
For Pattern A and Pattern H: written to disk only; skip-worktree applied so it cannot
be accidentally staged or committed; never merged.
For Pattern W: written to disk and committed to the bench branch immediately.

Pattern H additionally overlays `opencode.json` (see above) - no other pattern touches
this file.

No manual copy or edit step is required.

### Step 4 - Register in bench-registry.yaml

Add an entry to `bench-registry.yaml`:
```yaml
- id: ".02"
  pattern: A
  branch: feat/TC-004-add-ci-pipeline
  ticket: TC-004
  status: active
  created: YYYY-MM-DD
  notes: ""
```

### Step 5 - Update tasks.yaml

```yaml
  status: in_progress
  branch: feat/TC-004-add-ci-pipeline
  bench: ".02"
  started_at: YYYY-MM-DD
```

### Step 6 - Confirm to HIL

Report:
- Bench number and path
- Branch name
- Ticket assigned
- Ready for agent to open in that worktree

---

## Verification

- [ ] `git worktree list` shows the new bench
- [ ] Branch exists: `git branch --list feat/TC-004-*` (Pattern H: `git branch --list workspace/owner`)
- [ ] `.bench/assignment.md` is present on disk in the bench directory (gitignored, not committed)
- [ ] `AGENT.md` is present in bench directory
- [ ] Pattern A: `AGENT.md` has skip-worktree set (not tracked by git); Pattern W: `AGENT.md` is committed to the bench branch; Pattern H: both `AGENT.md` and `opencode.json` have skip-worktree set
- [ ] Pattern H only: `opencode.json` in the bench dir has `default_agent: hil-assistant` and is otherwise identical to the canonical `opencode.json`
- [ ] Pattern H only: `.bench/overlay-backup/` has restricted `AGENT.md.orig`, `opencode.json.orig`, and `SHA256SUMS` (mode 700 dir / 600 files)
- [ ] `bench-registry.yaml` updated (Pattern H: `locked: true` and real `created` date)
- [ ] `tasks.yaml` updated (Pattern H: not applicable - `.00` is not a ticket-scoped bench)

---

## In-Place `.00` Overlay Refresh

When `.01` changes the canonical `opencode.json` or the `.agents/bootstrap/bench-AGENT.md.pattern-h`
template, the existing, locked `.00` worktree must be re-materialized in place - **never**
torn down or rebased. `.00` is a long-living worktree (see [Bench Model](../bench/bench-model.md));
this is a `.01` maintenance action, run from the `.01` root against the existing `$BENCH_DIR`.

```sh
REPO_ROOT="$(git rev-parse --show-toplevel)"          # .01 root
BENCH_DIR="$(dirname "$REPO_ROOT")/AgenticCore.00"  # existing .00 worktree

# Re-materialize AGENT.md (skip-worktree is already set from initial provisioning -
# writing to the file in place does not require re-running update-index)
sed "1d" "$REPO_ROOT/.agents/bootstrap/bench-AGENT.md.pattern-h" > "$BENCH_DIR/AGENT.md"

# Re-materialize opencode.json (temp + mv so a jq failure never truncates the target)
jq '.default_agent = "hil-assistant"' "$REPO_ROOT/opencode.json" > "$BENCH_DIR/opencode.json.tmp"
mv "$BENCH_DIR/opencode.json.tmp" "$BENCH_DIR/opencode.json"

# Confirm the worktree is still clean (skip-worktree hides both files from status)
git -C "$BENCH_DIR" status --short
```

No `git worktree remove`, no rebase, no branch reset. Both commands are idempotent and
safe to re-run any time the source files change.

---

## Adopter Repair - Misconfigured `.00`

If an existing `.00` was provisioned before Pattern H existed (skip-worktree is set on
`AGENT.md` but the hil-assistant overlay was never written), it will show the `.01`
baseline-steward persona and `default_agent: lead-engineer` instead of `hil-assistant`.
Fix it in place with the same two commands as the refresh procedure above - no
reprovisioning or worktree recreation required:

```sh
REPO_ROOT="$(git rev-parse --show-toplevel)"          # .01 root
BENCH_DIR="$(dirname "$REPO_ROOT")/AgenticCore.00"  # existing, misconfigured .00 worktree

# Confirm the symptom first
grep -q "default_agent" "$BENCH_DIR/opencode.json" && \
  jq -r '.default_agent' "$BENCH_DIR/opencode.json"   # expect: lead-engineer (wrong)

# Overlay the correct AGENT.md
sed "1d" "$REPO_ROOT/.agents/bootstrap/bench-AGENT.md.pattern-h" > "$BENCH_DIR/AGENT.md"
git -C "$BENCH_DIR" update-index --skip-worktree AGENT.md

# Overlay the correct opencode.json (temp + mv so a jq failure never truncates the target)
jq '.default_agent = "hil-assistant"' "$REPO_ROOT/opencode.json" > "$BENCH_DIR/opencode.json.tmp"
mv "$BENCH_DIR/opencode.json.tmp" "$BENCH_DIR/opencode.json"
git -C "$BENCH_DIR" update-index --skip-worktree opencode.json

# Verify
jq -r '.default_agent' "$BENCH_DIR/opencode.json"     # expect: hil-assistant
git -C "$BENCH_DIR" status --short                     # expect: empty
```

If `update-index --skip-worktree` was never applied at all (both files show as modified
in `git status`), run the `update-index --skip-worktree` lines above before or after the
overlay writes - order does not matter.

---

## Teardown

Applies to Pattern A and Pattern W benches only. **Pattern H (`.00`) and `.01` are
never torn down** - use the in-place overlay refresh procedure above instead.

When the ticket reaches `merged`:
1. Verify bench is clean: `git -C "$BENCH_DIR" status`
2. Get HIL teardown authorization
3. `git worktree remove "$BENCH_DIR"`
4. `git branch -d "$BRANCH"` (after merge)
5. Update `bench-registry.yaml` status to `torn_down`
