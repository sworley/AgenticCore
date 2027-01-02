---
category: Governance
---

# ADR-0045: AgenticCore Bootstrap Architecture and Workspace-Boundary Enforcement

**Date:** 2026-12-16
**Revised:** 2026-12-28 (pre-release clarification of D10: session-state notes are machine-local/gitignored, not committed)
**Status:** accepted
**Supersedes:** ADR-0001
**Superseded by:** -

## Context

The framework's foundational structural decisions were recorded in **ADR-0001**
(Bootstrap Architecture) during the initial v0.0.1 design session. Since then the
**scratch-space / workspace-boundary handling has proven ambiguous and carries a
latent data-loss hazard**. `.tmp/README.md` describes `.tmp` as the
**workspace-root transient directory** and lists a **shared `.tmp` outside the
repo** (`<workspace>/.tmp/`) - a location that is not supported and that the
harness's read/write scope (the git collection root) does not cover. The same
guide presents `rm -rf .tmp/*` as safe, relying on the operator to keep only
scratch there. But durable material, automated config backups, and - as observed -
entire git worktrees have been placed in `.tmp`, so a blanket recursive removal can
erase non-scratch content without passing the worktree-teardown authorization +
`locked` check.

The bench model (ADR-0001 D4) stated only *"requires discipline at teardown -
orphaned worktrees accumulate if not cleaned."* The `locked` guardrail is a
`bench-registry.yaml` data field and an AGENT.md guardrail, **not** a
machine-enforced decision. The scratch boundary exists only as the AGENT.md
standing rule *"Ephemeral work stays local."* A recorded harness incident
(`harness-scratch-cleanup-bug.md`, archived at tag `archive/harness.cleanup.bug`,
`563bfb2`) exposed an avoidable elevated write that placed
a deliverable outside the writable root, and the session-cleanup wildcard that
could select linked worktrees.

Per the forward-only continuous-improvement convention (ADR-0035 D1), ADR-0001 is
**fully subsumed** and rewritten forward here, in the current decisions home, and
the new workspace-boundary and workbench-teardown decisions are added. **ADR-0045
supersedes ADR-0001** and embodies its substance.

## Decision

### D1 - Repository structure and namespace  *(subsumes ADR-0001 D1)*

The repository is a **monorepo** with dedicated top-level directories per concern.
All documentation lives in `mddocs/`. All agent configuration lives in `.agents/`
(canonical source) with tool-specific outputs generated to `.opencode/agents/` and
`.agentic/agents/`. Operational scripts live in `mddocs/scripts/`. Session state
and the task queue live in `.core/work/` and `tasks.yaml` at the root.

The `.01` namespace (git worktree) is the lead-engineer's home, `.00` is the HIL
workspace, and `.02+` are ephemeral per-ticket worker benches.

### D2 - Credential injection via direnv  *(subsumes ADR-0001 D2)*

All credentials are injected via `direnv` using `.envrc`, which reads from a
`pass` credential store with `$(pass show <path>)`. `.envrc` is not committed;
`.envrc.template` is committed as the reference. `.gitignore` excludes both
`.envrc` and `.envrc.local`. The `.envrc` detects the remote URL and selects the
credential path automatically.

### D3 - Documentation-first workflow with mdBook  *(subsumes ADR-0001 D3)*

All documentation lives in `mddocs/` and is built with **mdBook**; Mermaid
diagrams are supported via `mdbook-mermaid` and used only where they genuinely
clarify. `mddocs/` is the single source of truth - every ADR, runbook, and
procedure lives in `mddocs/` and is linked in `SUMMARY.md`.

### D4 - Agentic bench model and namespace hierarchy  *(subsumes ADR-0001 D4)*

Workspaces are **git worktrees** in a numbered namespace hierarchy: `.00` HIL
(long-living, owner-controlled), `.01` lead-engineer (long-living, owns the task
queue and bench lifecycle), `.02+` worker benches (ephemeral, provisioned per
ticket). Each suffix is a worktree checked out to a specific branch; context
isolation is enforced by worktree scope. Lead-engineer (`.01`) is the sole
orchestrator and never executes task work directly; bench leads (`.02+`) may not
write to the `.01` namespace, and context does not cross worktrees (a relay
protocol is required for cross-bench work).

### D5 - Agent definition propagation  *(subsumes ADR-0001 D5)*

Agent definitions are maintained in `.agents/` as the canonical source:
`<name>.md` (the agent body), `_meta.yaml` (per-agent metadata), and
`sync-agents.sh` (generates tool-specific outputs). The tool-specific directories
(`.opencode/agents/`, `.agentic/agents/`) are **auto-generated** and must not be
hand-edited; all changes go to `.agents/` first.

### D6 - Commit and push acceptance gate  *(subsumes ADR-0001 D6)*

All commits and pushes require explicit HIL acceptance before execution, enforced
in two layers: (1) the instruction layer (agents present a staged-change summary
and wait for explicit acceptance), and (2) the permission layer (`opencode.json`
sets `"git commit *": "ask"` and `"git push *": "ask"`). Acceptance signals are
`lgtm`, `commit it`, `go ahead`, `yes`; ambiguous signals (`ok`, `sure`) are not
acceptance.

### D7 - Branch protection and merge strategy  *(subsumes ADR-0001 D7; branch flow superseded by ADR-0026)*

Three permanent branch tiers: `main` (stable, merge-only), `dev` (active
development integration), `release/vX.Y.Z` (stable release lines). Feature/task
work uses short-lived branches from `dev` named `<type>/<ticket-id>-<short-slug>`;
merges use `git merge --no-ff`. Per **ADR-0026**, `dev` is the **integration +
durability surface and is never the release candidate**; release prep branches are
cut from `main`, and only complete/closed tickets' commits are cherry-picked onto
them, then curated to `main`. *(The wholesale "feat→dev→main→tag→release/*" flow is
replaced by ADR-0026.)*

### D8 - Workspace root  *(new)*

The **workspace root is the `.01` management-plane directory** (`<some-project>.01`),
which is the git collection root (`git rev-parse --show-toplevel`) and the startup
directory used by `start-codex.sh` / `start-opencode.sh`. The terms **startup
directory, workspace root, collection root, repo root, and project root** refer to
the same boundary. A change of working directory never changes the resolved root.

### D9 - Scratch-space boundary  *(new)*

**Scratch space is `<workspace-root>/.tmp/`.** There is **no** shared `.tmp`
outside the repo; the "outside the repo" manifestation in `.tmp/README.md` is
removed. Scratch space holds **only** disposable transient work (drafts, throwaway
scripts, downloads, logs, test output). It is bounded to the `.01` / workbench
location and is subject to session-close cleanup.

### D10 - Durable vs scratch  *(new)*

A **durable** artifact is one that must persist; it lives in a **tracked/committed
path** or a sanctioned home (`mddocs/`, `.agents/`, `.core/`, `docs/`), or a
`<project>.<NN>` workbench. **Scratch** is disposable. A durable-vs-scratch
distinction is maintained so the session-close scrub and any `rm -rf` **never**
target durable content; unknown / unregistered paths are preserved rather than
removed. (Enforced by the targeted session-close scrub at D13 and the
durable-vs-scratch rule, not by a blanket-machine `rm -rf` guard.)

A sanctioned home is a location boundary, not a git-tracking mandate:
`.core/work/session-state-*.md` are machine-local resume notes - gitignored and
never committed (they may contain local absolute paths). The durable decision
record is the ADRs, tickets, and git history, not the session note.

### D11 - Ephemeral rule intent  *(new)*

*"Ephemeral work stays local"* is a **boundary rule**, not a keep-forever rule: do
**not** place ephemeral work outside the `.01` / workbench location. Ephemeral
content is scrubbed at session close and is never a home for durable material.

### D12 - Workbench teardown enforcement  *(new)*

Benches are **peer `<project>.<NN>` worktrees**, never `.tmp` (carried from D4).
The `locked` guardrail is **machine-enforced for `git worktree remove`**: a
PreToolUse check resolves the target worktree path and blocks removal of a locked
bench, so a direct teardown cannot bypass the authorization + `locked` gate.
Recursive `rm -rf` / scrub of scratch space and `git worktree prune` are governed
by the durable-vs-scratch rule (D10) and the targeted session-close scrub (D13),
not by this hook. A `locked` worktree is never a target of scratch cleanup.

### D13 - Session-close scratch scrub  *(new)*

The session-close checklist **verifies `.tmp` is empty on first run** (a clean
baseline), then trusts new content is ephemeral and removes only identified
obsolete scratch items - preserving the tracked guide, unknown files, and work
needed next session.

## Consequences

**Positive:**
- One authoritative bootstrap + workspace-boundary record; no ambiguity between
  launch dir and collection root.
- `git worktree remove` on a locked bench is machine-blocked; scratch cleanup is
  a targeted session-close scrub that preserves durable / unknown content.
- Machine-enforced `locked` teardown prevents accidental workbench loss.
- `.tmp` clutter (backups, durable docs, workbenches) is prevented, not re-accumulated.
- Full subsumption keeps the history clean (supersede, not amend - ADR-0035).

**Negative / Trade-offs:**
- ADR-0045 is a large superseding record (embodies all of ADR-0001 + new decisions).
- ADR-0001 becomes a historical superseded record (ADR-0035 D5).
- Adds a session-close scrub step and a teardown check - small ceremony.
- The durable-vs-scratch distinction needs a maintained marker/rule.

**Neutral:**
- ADR-0001 remains as a historical superseded record; index / knowledge-map updated.

## Implementation Notes

- `.tmp/README.md`, `.gitignore` comments, and the AGENT.md standing rule reconciled.
- `session-close-checklist.md` gains a scratch-scrub step (with a first-run baseline).
- Worktree-teardown `locked` check (hook/script) + a bench-structure audit.
- Supersession ledger entry: `superseded: ADR-0001`, `superseding: ADR-0045`.
- Decision index + knowledge-map + `SUMMARY.md` updated; ADR-0001 lifecycle → `superseded`.
- **Revised 2026-12-28 (pre-release correction, ADR-0035 D1):** D10 clarified that
  `.core/work/session-state-*.md` are machine-local, gitignored notes (never
  committed); reconciled `AGENT.md`, `session-close-checklist.md`,
  `repository-structure.md`, `.core/work/README.md`, the `hil-assistant` /
  Pattern H session-save templates, and `provision-worker-bench.md`.
