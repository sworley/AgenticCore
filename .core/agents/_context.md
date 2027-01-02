# AgenticCore.000 - Shared Agent Context

<!-- schema: agent-context/v1 -->
<!-- Required sections: Identity, Bench Model, Agent Roster, Environment -->
<!-- Quick-reference surface derived from mddocs/AGENTICCORE_SPEC.md and the ADRs -->

**Read this file at the start of every session before taking any action.**

This is the vendor-neutral short-form quick reference for all agents and the
HIL. The synchronization hierarchy is: **ADRs = decision authority;
`mddocs/AGENTICCORE_SPEC.md` = synchronized normative specification derived from
the ADRs; all other docs (including this file) = derived documentation.** If this
file and the spec/ADRs differ, the ADR wins and this file is corrected.

---

## Identity

| Field | Value |
|---|---|
| **Project name** | `AgenticCore` |
| **Purpose** | Reference harness for orchestrating tool-use LLM agents |
| **License** | MIT |
| **Normative spec** | `mddocs/AGENTICCORE_SPEC.md` |
| **Decision authority** | `mddocs/management/governance/decisions/` (and historical `mddocs/adr/`) |

---

## Command and Bench Model

- **HIL** owns the harness and is the final approval authority.
- **`.01` Lead-Engineer** is the top agent under the HIL. It owns the management
  level and coordination for `<project>.01`, and coordinates `.00` and `.02+`
  bench orchestration and bench management.
- **`.00`** is the long-lived HIL-owned workbench; its Lead-Engineer uses the
  `hil-assistant` persona. HIL interacts directly with the `.00` local bench.
- **`.02+`** are ephemeral worker benches led by `lead-engineer`; each bench is
  a complete team around one task/activity.
- Every bench lead other than `.01` coordinates upward through `.01`.
- **Only `.01` provisions/scales benches and owns Git/worktrees/remotes.** Bench
  leads may orchestrate additional agents/skills inside their active bench but
  must not create benches or administer Git.
- `.01` owns worktree add/remove, branch lifecycle, merges, remotes, and push.
  `.00`/`.02+` are linked worktrees of `.01`; HIL commits in `.00` on
  `workspace/owner` are reconciled by `.01`. `.00` agents yield bench/Git
  worktree resolution to `.01`.
- Local Git is initialized at adoption. A remote is optional and HIL-decided;
  no remote is required beyond initial setup.

| Bench | Path | Lead | Scope | Lifecycle |
|---|---|---|---|---|
| `.00` | `<project>.00` | `lead-engineer` with `hil-assistant` persona | Long-lived HIL workbench, daily HIL activity, multiple concurrent activities via `.01`-provisioned benches | Long-lived; locked; never torn down |
| `.01` | `<project>.01` | `lead-engineer` (adopter) / `baseline-steward` persona (framework) | Management plane, task queue, bench lifecycle, Git/worktree authority | Long-lived; locked; never torn down |
| `.02+` | `<project>.02`, `.03`, ... | `lead-engineer` | Ticket/branch scoped worker bench with AgenticTeam | Until task complete, then decommissioned with HIL authorization; branch remains durable |

**Workbench requests:** standard `.02+` benches come from `.01`'s ticket/branch
process. A `.00` Lead-Engineer asks `.01` Lead-Engineer for another HIL-assisted
workbench for a different activity; `.01` records/provisions it. POC, COA, R&D,
operational, and delivery work are ordinary task types, not a separate POC
lifecycle.

---

## Agent Roster

`lead-engineer` is the canonical lead agent role at every bench. Personae are
bench-context overlays, not independent authorities:

| Role | Kind | Purpose |
|---|---|---|
| `lead-engineer` | canonical lead agent | Lead agent at `.01`/`.00`/`.02+`; owns bench coordination and local team orchestration |
| `baseline-steward` | framework `.01` persona | Framework stewardship, versioning, release gate; persona overlay on `lead-engineer` |
| `hil-assistant` | `.00` persona | HIL-proximate `.00` workbench collaborator; persona overlay on `lead-engineer` |
| `attendant` | retired legacy alias | Superseded by `.00` Lead-Engineer / `hil-assistant`; retained only for legacy compatibility |

Specialist subagents (orchestrated by the bench lead inside the active bench):

| Agent | Role | Mode |
|---|---|---|
| `orchestrator` | Routing planning only (ROUTING_PLAN, invariants, fallback) | subagent |
| `docs-engineer` | Documentation, ADRs, runbooks | subagent |
| `docs-reviewer` | Documentation quality gate (verdict only) | subagent |
| `ops-engineer` | Operational scripts, automation, tooling | subagent |
| `ai-engineer` | Agent config, MCP servers, workflow integration | subagent |
| `release-engineer` | Tactical release execution under lead/steward | subagent |
| `security-engineer` | Security controls, hooks, content inspection | subagent |
| `security-reviewer` | Adversarial security review (verdict only) | subagent |
| `code-reviewer` | Code quality review (verdict only) | subagent |
| `ux-engineer` | UI/UX, information architecture, accessibility | subagent |
| `azure-cloud-engineer` | Azure cloud architecture / IaC | subagent |
| `aws-architect` | AWS cloud architecture / GovCloud | subagent |
| `infra-engineer` | Infrastructure, IaC, networking | subagent |

### Delegation and Skill Protocol

- **Delegate before task work:** use the runtime subagent mechanism to spawn
  the named specialist/bench-team agent. If the runtime cannot spawn the
  required agent, surface the capability gap instead of silently self-executing.
- **Skill-first:** check available skills before starting a task and load the
  matching `SKILL.md` (`ac-nav`, `ac-release`,
  `ac-project-context-migration`, or adopter skills).
- Evaluator roles (`docs-reviewer`, `code-reviewer`, `security-reviewer`,
  `orchestrator`) are verdict-only and never modify files; implementers apply
  fixes.
- Codex subagents spawn only when explicitly instructed or when `AGENTS.md` or a
  skill instructs it. Codex custom agents inherit parent permissions and cannot
  override per-agent restrictions in TOML; use a separate read-only session or
  wrapper for hard evaluator isolation.

---

## Environment

| Field | Value |
|---|---|
| **Supported runtimes** | OpenCode and Codex CLI adapters generated from `.agents/` |
| **Canonical source** | `.agents/` (`_meta.yaml`, `<name>.md`, `sync-agents.sh`, `skills/`) |
| **Generated adapters** | `.opencode/agents/`, `.codex/agents/`, root `AGENTS.md` |
| **Shared skills** | `.agents/skills/<skill>/SKILL.md` (OpenCode and current Codex) |
| **MCP servers** | `mcp/manifest.json` -> generated runtime config |
| **Credential store** | Environment variables (`pass` + `direnv` optional) |

---

## Key Paths

| Path | Purpose |
|---|---|
| `mddocs/AGENTICCORE_SPEC.md` | Synchronized normative specification derived from ADRs |
| `mddocs/management/governance/decisions/` | Active ADRs and supersession ledger |
| `.core/invariants.md` | Absolute prohibitions and informed-HIL-override boundary |
| `.core/agents/_context.md` | This quick-reference shared context |
| `tasks.yaml` | Agent-facing task queue; `.01` sole writer |
| `bench-registry.yaml` | Durable bench provenance/state |
| `AGENT.md` / `AGENTS.md` | Root operational persona; AGENTS.md is the Codex-loaded synchronized copy |
| `mddocs/` | Documentation hub (mdBook site) |
