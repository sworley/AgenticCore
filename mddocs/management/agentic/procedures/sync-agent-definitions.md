---
document_type: procedure
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Sync agent definitions
---

# Procedure: Sync Agent Definitions

**Purpose:** Propagate changes from the canonical `.agents/` source to tool-specific
agent directories (`.opencode/agents/` for opencode, `.codex/agents/` for codex).

**Script:** `.agents/sync-agents.sh`
**When to run:** After any change to `.agents/<name>.md` or `.agents/_meta.yaml`

---

## Prerequisites

- Python 3 available (`python3 --version`)
- Changes committed to `.agents/` (or staged)

---

## Procedure

### Step 1 - Preview changes (dry run)

```sh
.agents/sync-agents.sh --dry-run
```

Review the output to confirm the expected files will be written.

### Step 2 - Run the sync

```sh
.agents/sync-agents.sh
```

### Step 3 - Review generated files

```sh
git diff .opencode/agents/ .codex/agents/ AGENTS.md
```

Confirm the diffs match your intent.

### Step 4 - Stage and commit

```sh
git add .agents/ .opencode/agents/ .codex/agents/ AGENTS.md
git status
# Present summary to HIL and wait for LGTM
git commit -m "feat: update agent definitions [AC-NNNN]"
```

---

## Verification

- [ ] No errors during sync
- [ ] Generated files have correct metadata (OpenCode description/mode/permission; Codex name/description/model/developer_instructions)
- [ ] Agent body is present and not truncated
- [ ] AUTO-GENERATED marker present at top of each generated file (HTML comment for OpenCode, `#` comment for Codex TOML)

---

## Rollback

If generated files are incorrect:
```sh
git checkout .opencode/agents/ .codex/agents/ AGENTS.md
```

Fix the canonical source and re-run the sync.

---

## Environment Validation

Run before starting any development session:

```sh
./mddocs/scripts/check-env.sh
```

Checks:
- `GIT_HOST` set
- `GIT_TOKEN` set
- `direnv` active (`DIRENV_DIR` set)
- `pass` store accessible
- `mdbook` available
