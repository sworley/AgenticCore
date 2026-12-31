---
id: SH-0011-doc
document_type: script-docs
status: active
lifecycle: active
title: Adopter onboarding wrapper (script docs)
domain: Management
category: Adoption
process: adoption-onboarding
owner: release-engineer
allowed_in_adopter_repos: false
related:
  paths:
    - adopt.sh
    - ../export-framework.sh
    - ../../management/reference/adoption/bootstrap-new-project.md
    - ../test-adopt-target-handling.sh
---

# adopt.sh

<a href="adopt.sh" download>Download adopt.sh</a> · bash · [Runbook](../../management/reference/adoption/bootstrap-new-project.md)

Single-command adopter onboarding - wraps README [Quick Start
(Adopter)](../../../README.md#quick-start-adopter) steps 3-7 (create target, run
`export-framework.sh`, validate, generate runtime adapter settings). Steps 2 (clone) and 8
(open an agentic session) remain manual.

Key behaviors:

- **`--target` is optional when stdin is a TTY.** If omitted, the script prompts
  interactively with a suggested path based on the TC-074 convention
  (`<workdir>/<toolset>/<host>/<group>/<project>`). Required in non-interactive mode.
- **Confirmation before `mkdir -p`.** Whether `--target` came from a flag or a prompt,
  the resolved path is echoed and requires explicit `y` confirmation before the
  directory is created. Any other input aborts with no side effects.
- **`-y` / `--yes`** skips the confirmation prompt for scripted or non-interactive use.
  `adopt.sh` automatically forwards `--yes` to `export-framework.sh` so the path is
  not confirmed a second time.
- **Relative `--target` paths work** (TC-084) - e.g. `--target ./my-project` is
  canonicalized to an absolute path immediately after `mkdir -p` (`./my-project.01`).
- **The `.01` management-layer suffix is always appended.** `--target` is your base
  project name; the harness appends `.01` (so `./my-project` -> `./my-project.01`, and
  `./myproject.v0.01` -> `./myproject.v0.01.01`).
- **`--dry-run`** skips the confirmation prompt entirely (zero side effects end to end).
- **Python environment is provisioned (Step 5).** After the export, `adopt.sh` runs
  `python-env.sh` in the target: it creates `<target>/.venv`, installs the pinned
  `requirements.txt`, and validates the harness's Python modules (`mcp`, `yaml`,
  `fastmcp`) import. It then builds `.envrc` from `.envrc.template` so the venv is
  **sourced automatically** on `cd` - but only after you run **`direnv allow`** once in
  the project (the first `cd` into a newly created `.envrc` always requires it). See
  [python-env.sh](python-env.md).
- **Toolchain is checked (Step 6).** `adopt.sh` runs `toolchain.sh --check` against the
  docs/dev toolchain (`mdbook`, `typos`, `gh`, `jq`). If everything is present at or
  above its pinned version it proceeds; if a required or optional tool is missing or
  below its pin it offers to **install/update or skip** (interactive). Skipping does not
  fail adoption - it prints a note on what was skipped and its impact, then continues.
  Nothing is force-installed unless you choose to. See [toolchain.sh](toolchain.md).
- **`.00` HIL workspace is provisioned (Step 9).** After the export repo/initial
  commit exists and the adapter step has run, `adopt.sh` creates the sibling `.00`
  worktree (`provision-bench.sh --pattern h`, branch `workspace/owner`, Pattern H,
  `hil-assistant`, `locked: true`) and adds its `bench-registry.yaml` entry with the
  real created date. It then commits adoption-generated tracked changes in `.01`
  (`bench-registry.yaml`, adapter start scripts/agent outputs) using `git add -u` on
  those managed paths only, so the `.01` working tree is clean after adoption; it
  never stages untracked/customer files (Flow B customer files stay untouched).
  It refuses to overwrite an existing sibling `.00`; failure is a post-export
  validation failure and `.00` is left absent/unrecorded. `--dry-run` reports only.
  Agents never auto-provision `.00`; HIL-directed provisioning uses the same command.
  See
  [Pattern H](../../management/architecture/system/provision-worker-bench.md#pattern-h--provisioning-the-00-hil-worktree).
- **`--migrate-projects <dir>`** carries project contexts from a prior harness
  root (`mddocs/projects/` or `projects/`) or a `projects/` directory into the new
  `.01` target's `mddocs/projects/` plane during Flow A adoption using
  **preserve/raw import** (ADR-0049): byte-for-byte hash-verified copy, advisory
  framework-doc metadata/link/em-dash/nav/non-secret privacy findings, only
  secrets/credentials/CUI blocking, and migration provenance recorded in
  `mddocs/projects/migration-manifest.yaml` plus compact per-context snapshot
  sidecars (no per-file hash map by default). Migration
  bootstraps the target `.venv` through `mddocs/scripts/setup/python-env.sh`
  before running so `migrate-projects.py` and `generate-summary.py` have pinned
  PyYAML even when the host `python3` lacks it; Step 5 then reuses/validates that
  environment. The source is resolved/validated before any mutation (exists +
  accepted shape) and shown in the target confirmation for acknowledgment; it is
  read-only. Passed through to `export-framework.sh --migrate-projects`
  (destination implicit). Rejected with `--flow rehome` or `--regen`; use the
  `ac-project-context-migration` skill for existing harnesses.
- **`--migrate-exclude <glob>`** repeatable pass-through to
  `migrate-projects.py --exclude` for `--migrate-projects`: drops a
  source-relative path/glob from the migration scope before apply (for example
  `acme/evidence/large-snapshot.yaml`). Requires `--migrate-projects` and is
  shown in the target confirmation. This is exclusion, not a false-positive
  secret waiver.
- **MCP servers are preflighted (Step 7).** `adopt.sh` runs
  `mcp-config.py --check-servers` in the target: every manifest MCP server
  (`rag-docs`, `review-ledger-security`, `review-ledger-reviews`) is started and
  must complete the MCP initialize handshake. This warms each server's dependency
  environment and catches a non-starting server before the first agent session.
- **`--tool none|opencode|codex`** selects an agent-runtime adapter (default
  `none` = bring your own). Prompted interactively if omitted and stdin is a TTY.
  `opencode` generates local opencode config + `start-opencode.sh`; `codex` writes a
  `.codex/` reference + `start-codex.sh`. The harness core is tool-agnostic.
- **`--regen`** force-regenerates the agent adapter and re-applies the model
  distribution, refreshing the framework's canonical agent source and setup scripts
  into the target while preserving its `.agents/model-profile.yaml`. On an existing
  framework export it skips the full re-export and updates agents/models in place -
  a fast way to bring a project up to date with newer agents or models. On a fresh
  target it runs after the normal export.

```bash
{{#include adopt.sh}}
```
