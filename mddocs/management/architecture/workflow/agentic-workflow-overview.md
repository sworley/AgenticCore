---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Architecture
purpose: Overview of the agentic workflow model
---

# Agentic Workflow Overview

## What This Framework Does

AgenticCore provides a structured model for running AI agent teams across
Git-worktree benches while maintaining human-in-the-loop (HIL) control at all
critical gates. The normative contract is `mddocs/AGENTICCORE_SPEC.md` (derived
from the ADRs); agent definitions are canonical in `.agents/` and generated for
OpenCode and Codex.

## Command and Workflow Model

```mermaid
flowchart TD
    HIL[HIL / Owner] -->|"tasking · approvals · merges · remote"| L01[lead-engineer .01]
    HIL <-->|"direct .00 local bench"| L00[lead-engineer .00 · hil-assistant persona]
    L01 <-->|"bench requests · branch reconciliation · .00 refresh"| L00
    L01 -->|"route · delegate"| Orch[orchestrator / specialists]
    L01 -->|"provision · task · integrate"| Bench[worker workbench .02+ · bench lead + AgenticTeam]
    L00 -->|"local orchestration"| T00[.00 AgenticTeam]
    Bench -->|"local orchestration"| TB[bench AgenticTeam]
    Bench -->|"branch_ready via relay"| L01
    L01 -->|"surface for review"| HIL
    HIL -->|"LGTM"| L01
    L01 -->|"integrate via HIL-owned PR; push if remote configured"| Int[integration branch: dev (framework) / main (adopter)]
    L01 -->|"refresh worktrees when directed"| L00
```

- **HIL** owns the harness and is final authority.
- **`.01` Lead-Engineer** is the top agent under the HIL, responsible for the
  entire management level and `<project>.01` coordination, and coordinates
  `.00` and `.02+` bench orchestration and management.
- **`.00` Lead-Engineer** uses the `hil-assistant` persona and works directly
  with the HIL on the long-lived `.00` workbench.
- Every bench is provisioned as a complete team around one task/activity. Bench
  leads orchestrate local agents/skills inside their bench, but only `.01`
  provisions/scales benches and owns Git/worktree/remote administration.
- **No ADR amendments:** decisions evolve by successor ADRs (ADR-0035); the
  synchronized spec is derived from ADRs; all other docs derive from the spec.

## The HIL Acceptance Gate

The HIL is the owner and final authority. Gates that require HIL approval:

- every merge to the integration/release branch through the HIL-owned PR flow
  (`dev` is the framework integration branch; `main` receives curated releases per
  ADR-0026);
- every push when a remote is configured;
- every worktree teardown;
- every external-facing action (publish, deploy);
- modifications to `.00` (per-action HIL direction, Invariant 7).

The canonical acceptance signal is **"lgtm"**.

## Task Flow

1. `.01` Lead-Engineer surfaces a `ready` task from `tasks.yaml` (or converts a
   `.00` HIL-assisted request into a ticket/branch).
2. `.01` provisions a complete-team workbench (`.00` or `.02+`) on a branch.
3. Bench lead orchestrates its AgenticTeam, commits on its assigned branch, and
   relays status through `relay-pending.md`; `.00` requests go through `.01`.
4. `.01` surfaces for HIL review.
5. HIL reviews and signals LGTM.
6. `.01` reconciles/merges the branch under governance, pushes if a remote is
   configured and HIL approves, and refreshes worktrees (including `.00`) when
   directed.
7. The workbench is decommissioned with HIL authorization; the branch remains
   durable unless the HIL explicitly retires it.

## Delegation and Skill Protocol

The Lead-Engineer delegates before task work using the runtime's subagent
mechanism with the named specialist/bench-team agent, and checks/loads matching
skills before starting a task. If the runtime cannot spawn the required agent,
the lead surfaces the capability gap rather than silently self-executing.

## Agent Roles and Personae

| Role | Kind | Invoked By |
|---|---|---|
| `lead-engineer` | canonical lead agent | HIL (`.01`/`.00`) or `.01` lead (`.02+`) |
| `baseline-steward` | framework `.01` persona overlay | `.01` framework context |
| `hil-assistant` | `.00` persona overlay | HIL direct `.00` interaction |
| `orchestrator` | subagent | lead for complex/multi-specialist routing |
| `docs-engineer` | subagent | lead for documentation work |
| `docs-reviewer` | subagent | lead for documentation gate |
| `code-reviewer` | subagent | lead for code-review gate |
| `security-engineer` | subagent | lead for security controls |
| `security-reviewer` | subagent | lead for adversarial security gate |
| `ai-engineer` | subagent | lead for agent config and MCP |
| `ops-engineer` | subagent | lead for scripts/automation |
| `release-engineer` | subagent | lead/steward for tactical releases |
| `ux-engineer`, cloud/infra specialists | subagent | lead for domain work |

`attendant` is retired; legacy compatibility alias only.

## Documentation as the Backbone

- Decisions -> ADRs in `mddocs/management/governance/decisions/` (historical in `mddocs/adr/`).
- Normative synthesis -> `mddocs/AGENTICCORE_SPEC.md`.
- Operational procedures -> runbooks under `mddocs/management/`.
- Session memory -> `.core/work/session-state-*.md` (machine-local, gitignored).
- Task tracking -> `tasks.yaml`.
