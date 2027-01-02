---
id: SEED-CONTEXT
document_type: seed-template
status: template
lifecycle: template
domain: Management
purpose: provisioned-workspace shared agent context template
---

# __SLUG__ - Shared Agent Context

<!-- schema: agent-context/v1 -->
<!-- Required sections: Identity, Bench Model, Agent Roster, Environment -->
<!-- Quick-reference surface derived from mddocs/AGENTICCORE_SPEC.md and the ADRs -->
<!-- INSTRUCTIONS: fill in the Identity, Environment, and Key Paths sections -->
<!-- for your project. Remove these instruction comments once populated.         -->

**Read this file at the start of every session before taking any action.**

This is the vendor-neutral short-form quick reference for all agents and the HIL. The
documentation authority order is: **ADRs collectively are the decision authority;
`mddocs/AGENTICCORE_SPEC.md` is the synchronized normative specification derived from
the ADRs; all other docs (including this file) are derived documentation (ADR-0052).**
If this file and the spec/ADRs differ, the ADR wins and this file is corrected.

---

## Session-Open Checklist

Every agent must complete these steps before starting any task:

1. Read this file (`.core/agents/_context.md`) - you are here
2. Run `git status` - confirm the worktree is on the correct branch and clean
3. Check `tasks.yaml` - identify any `in_progress` tasks that belong to you
4. If picking up an interrupted task, read the task's `steps` field for where it left off

---

## Identity

| Field | Value |
|-------|-------|
| **Project name** | `__SLUG__` |
| **Purpose** | <!-- fill in: what this project is for --> |
| **License** | <!-- fill in --> |
| **Decision authority** | `mddocs/management/governance/decisions/` (and historical `mddocs/adr/`) |
| **Normative spec** | `mddocs/AGENTICCORE_SPEC.md` |
| **Git remote** | <!-- fill in: optional; local Git is the baseline, remote is HIL-decided --> |

---

## Command and Bench Model

- **HIL** owns the harness and is the final approval authority.
- **`.01` Lead-Engineer** is the top agent under the HIL. It owns the management level
  and coordination for `<project>.01`, and coordinates `.00` and `.02+` bench
  orchestration and bench management.
- **`.00`** is the long-lived HIL-owned workbench; its Lead-Engineer uses the
  `hil-assistant` persona. HIL interacts directly with the `.00` local bench.
- **`.02+`** are ephemeral worker benches led by `lead-engineer`; each bench is a
  complete AgenticTeam around one task/activity.
- Every bench lead other than `.01` coordinates upward through `.01`.
- **Only `.01` provisions/scales benches and owns Git/worktrees/remotes.** Bench leads
  may orchestrate additional agents/skills inside their active bench but must not create
  benches or administer Git.
- `.01` owns worktree add/remove, branch lifecycle, merges, remotes, and push. `.00`/
  `.02+` are linked worktrees of `.01`; HIL commits in `.00` on `workspace/owner` are
  reconciled by `.01`. `.00` agents yield bench/Git worktree resolution to `.01`.
- Local Git is initialized at adoption. A remote is optional and HIL-decided; no remote
  is required beyond initial setup.

| Bench | Path | Lead | Scope | Lifecycle |
|---|---|---|---|---|
| `.00` | `__SLUG__.00` | `lead-engineer` with `hil-assistant` persona | Long-lived HIL workbench/daily activity; AgenticTeam; additional HIL activities via `.01`-provisioned benches | Long-lived; locked; never torn down |
| `.01` | `__SLUG__.01` | `lead-engineer` | Management plane, task queue, bench lifecycle, Git/worktree authority; AgenticTeam | Long-lived; locked; never torn down |
| `.02+` | `__SLUG__.02`, `.03`, ... | `lead-engineer` | Ticket/branch-scoped worker bench with complete AgenticTeam | Until task complete, then decommissioned with HIL authorization; branch remains durable |

**Rule:** every bench is a complete team around one task/activity. `.00` requests for
additional HIL-assisted workbenches go through `.01`. POC, COA, R&D, operational, and
delivery work are ordinary task types under the `.00`/bench model; there is no separate
POC lifecycle.

Bench registry: `bench-registry.yaml`

---

## Task Queue

- **Location:** `tasks.yaml`
- **Human-readable backlog:** `mddocs/backlog.md`

### Task Lifecycle

```
backlog -> ready -> claimed -> in_progress -> branch_ready -> awaiting_user_review -> accepted -> merged -> released
```

Only `.01` `lead-engineer` writes to `tasks.yaml` (including setting `ready`); bench
leads relay status through `relay-pending.md`. `cancelled` is available at any stage;
`released` is the framework terminal state (ADR-0026). `branch_ready` means artifacts
are committed on the bench branch; a push is not a universal precondition (a remote is
optional and every push is HIL-gated).

### Current Task State

**Live source:** `tasks.yaml` - always authoritative. At session open, scan for
`in_progress` items and cross-reference against `bench-registry.yaml` to confirm no
bench is doing duplicate work.

---

## Environment

| Field | Value |
|---|---|
| **Hardware** | <!-- fill in --> |
| **OS** | <!-- fill in --> |
| **Shell** | <!-- fill in --> |
| **Primary runtimes** | OpenCode, Codex (or another supported adapter) |
| **Credential store** | <!-- fill in --> |

**Confirmed toolchain:** <!-- fill in, e.g. `git`, `gh`, `mdbook`, `cargo`/Rust, `uv`, `jq` -->

---

## Agent Tool Directories

This project supports **OpenCode and Codex** (and any future runtime adapter). Each has
its own generated agent directory with tool-specific metadata. They stay in sync via the
`.agents/` canonical source layer.

| Path | Tool | Format | Notes |
|------|------|--------|-------|
| `.agents/` | (canonical source) | Body only - no frontmatter | **Edit here first** - single source of truth |
| `.agents/_meta.yaml` | (canonical source) | YAML - per-agent metadata/config | Drives sync script |
| `.agents/sync-agents.sh` | (sync script) | POSIX sh | Run after any agent body or meta change |
| `.opencode/agents/` | OpenCode | `description:` + `mode:` frontmatter | AUTO-GENERATED - do not hand-edit |
| `.codex/agents/` | Codex | TOML (`developer_instructions`) | AUTO-GENERATED - do not hand-edit |
| `AGENTS.md` | Codex | Full copy of `AGENT.md` | AUTO-GENERATED - do not hand-edit |

**Rule:** Never hand-edit `.opencode/agents/`, `.codex/agents/`, or `AGENTS.md` directly.
All agent changes go through `.agents/<name>.md` + `_meta.yaml`/`AGENT.md`, then run
`.agents/sync-agents.sh`.

---

## Agent Roster

`lead-engineer` is the canonical lead agent role at every bench. Personae are
bench-context overlays, not independent authorities:

| Role | Kind | Purpose | Invoked By |
|---|---|---|---|
| `lead-engineer` | canonical lead agent | Lead agent at `.01`/`.00`/`.02+`; owns bench coordination and local team orchestration | User / `.01` |
| `hil-assistant` | `.00` persona | HIL-proximate `.00` workbench collaborator; persona overlay on `lead-engineer` | User (`.00`) |
| `attendant` | retired legacy alias | Compatibility only; use `.00` Lead-Engineer / `hil-assistant` | none |

Specialist subagents (orchestrated by the bench lead inside the active bench):

| Agent | Role | Mode |
|---|---|---|
| `orchestrator` | Routing planning only (ROUTING_PLAN, invariants, fallback) | subagent |
| `docs-engineer` | Documentation, ADRs, runbooks | subagent |
| `docs-reviewer` | Documentation quality gate (verdict only) | subagent |
| `code-reviewer` | Code quality review (verdict only) | subagent |
| `ops-engineer` | Operational scripts, automation, tooling | subagent |
| `ai-engineer` | Agent config, MCP servers, workflow integration | subagent |
| `release-engineer` | Tactical release execution under lead/steward | subagent |
| `security-engineer` | Security controls, hooks, content inspection | subagent |
| `security-reviewer` | Adversarial security review (verdict only) | subagent |
| `ux-engineer` | UI/UX, information architecture, accessibility | subagent |
| `azure-cloud-engineer` | Azure cloud architecture / IaC | subagent |
| `aws-architect` | AWS cloud architecture / GovCloud | subagent |
| `infra-engineer` | Infrastructure, IaC, networking | subagent |

<!-- Add project-specific agents here if your project introduces new specialist roles. -->

### Delegation and Skill Protocol

- **Delegate before task work:** use the runtime subagent mechanism to spawn the named
  specialist/bench-team agent. If the runtime cannot spawn the required agent, surface
  the capability gap instead of silently self-executing.
- **Skill-first:** check available skills before starting a task and load the matching
  `SKILL.md` (`ac-nav`, `ac-release`, `ac-project-context-migration`, or adopter skills).
- Evaluator roles (`docs-reviewer`, `code-reviewer`, `security-reviewer`,
  `orchestrator`) are verdict-only and never modify files; implementers apply fixes.
- Codex subagents spawn only when explicitly instructed or when `AGENTS.md` or a skill
  instructs it. Codex custom agents inherit parent permissions and cannot override
  per-agent restrictions in TOML; use a separate read-only session or wrapper for hard
  evaluator isolation (ADR-0053).

### Two-Role Documentation Model

| Role | `docs-engineer` | `docs-reviewer` |
|------|-----------------|-----------------|
| **Purpose** | Author and maintain documentation | Evaluate documentation quality before acceptance |
| **Gate type** | Implementation (writes and edits) | Quality gate (evaluates before branch_ready) |
| **Produces** | ADRs, runbooks, SPEC/nav updates | Verdict: `APPROVED` / `APPROVED WITH NOTES` / `BLOCKED` |
| **Can fix findings?** | Yes | No - escalates to docs-engineer |

### Two-Role Security Model

| Role | `security-engineer` | `security-reviewer` |
|------|---------------------|---------------------|
| **Purpose** | Build and operate security controls | Evaluate architecture decisions before acceptance |
| **Gate type** | Content inspection (pre-action) | Architecture sign-off (pre-acceptance) |
| **Produces** | Working changes, runbooks, hook logic | Verdict: `APPROVED` / `APPROVED WITH NOTES` / `BLOCKED` |
| **Can implement remediations?** | Yes | No - escalates to security-engineer |

---

## Key Paths

| Path | Purpose |
|------|---------|
| `mddocs/AGENTICCORE_SPEC.md` | Synchronized normative specification derived from ADRs |
| `mddocs/management/governance/decisions/` | Active ADRs (ADR-0029 onward), index, supersession ledger |
| `mddocs/adr/` | Historical ADRs (ADR-0000 through ADR-0028) |
| `.agents/` | Canonical agent definitions and skills (single source of truth) |
| `.agents/_meta.yaml` | Per-agent metadata/config for OpenCode and Codex |
| `.agents/sync-agents.sh` | Generates `.opencode/agents/`, `.codex/agents/`, and `AGENTS.md` |
| `.agents/bootstrap/` | Provision templates (bench assignment, AGENT.md patterns, context template) |
| `.agents/skills/` | Shared canonical skills (`SKILL.md`) |
| `.opencode/agents/` | OpenCode agent definitions (AUTO-GENERATED - do not hand-edit) |
| `.codex/agents/` | Codex custom agent definitions (AUTO-GENERATED - do not hand-edit) |
| `AGENTS.md` | Codex-loaded synchronized copy of `AGENT.md` (AUTO-GENERATED) |
| `tasks.yaml` | Agent-facing task queue; `.01` sole writer |
| `bench-registry.yaml` | Bench state registry |
| `.core/hooks/` | Runtime hook scripts (Stop, PreToolUse, PostToolUse) |
| `.core/bootstrap/settings.local.json.template` | Committed hook settings template |
| `.core/agents/_context.md` | Shared agent context (this file) |
| `.core/work/` | Session-state notes (machine-local, gitignored) and schema |
| `mddocs/` | Documentation hub (mdBook site) |
| `mddocs/management/agentic/procedures/` | Operational runbooks/procedures |
| `mddocs/scripts/` | Automation scripts |
| `mddocs/SUMMARY.md` | mdBook table of contents (generated from `mddocs/nav.yaml`) |

---

## Multi-Tool Note

This project supports **OpenCode and Codex** as first-class runtime adapters:

- **OpenCode** reads `.opencode/agents/`, `opencode.json`, and the instructions chain.
- **Codex** reads `.codex/agents/`, generated `.codex/config.toml`, and root `AGENTS.md`
  (a synchronized full copy of `AGENT.md`, not a bare pointer).

Both runtimes read `AGENT.md`/`AGENTS.md`, `PROCESS.md`, and this context file. Agent
definitions are regenerated from the canonical `.agents/` source by `sync-agents.sh`.
Codex custom agents inherit parent permissions; evaluator/orchestrator restrictions are
instruction-only unless run in a separate read-only session/wrapper (ADR-0053).

**Branch naming:** `<type>/<ticket-id>-<short-slug>`
Prefixes: `feat/`, `fix/`, `docs/`, `chore/`, `security/`

**Commit discipline:** Commit after each discrete unit of work. Do not accumulate changes
across multiple subtasks before committing. See the session-continuity runbook:
`mddocs/management/agentic/procedures/session-continuity.md`
