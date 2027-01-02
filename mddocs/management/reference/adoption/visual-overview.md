---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Reference
purpose: Single-page visual map of bench hierarchy, command structure, and AgenticTeams
---

# Visual Overview

A single-page map of how AgenticCore works: the HIL command structure, bench
hierarchy, workbench teams, task/branch workflow, and personae. The normative
contract is `mddocs/AGENTICCORE_SPEC.md`; ADRs are the decision authority.

---

## 1. Command Structure and Bench Hierarchy

A **project-space** is staged first and is not a repository. When it adopts the
AgenticCore harness it becomes `<project-space>.01`, the git-initialized
management repo and top agent bench. The HIL owns the harness; the `.01`
Lead-Engineer is the top agent under the HIL, responsible for the entire
management level and project coordination for `<project>.01`, and coordinates
`.00` and `.02+` bench orchestration and bench management.

```mermaid
flowchart TD
    HIL["AgenticCore.HIL - owner"] --> L01["<project>.01 - Lead-Engineer<br/>management level, task queue, Git/worktree authority"]

    L01 --> B00["<project>.00 - long-lived HIL workbench<br/>Lead-Engineer · hil-assistant persona<br/>AgenticTeam"]
    L01 --> B02["<project>.02+ - worker workbenches<br/>Lead-Engineer + AgenticTeam<br/>one task/branch per bench"]

    HIL <-->|"direct local .00 workbench"| B00
    L01 <-->|"bench requests · branch reconciliation · .00 refresh"| B00
    L01 <-->|"task · relay · integration"| B02
```

### Namespace Summary

| Namespace | Role | Persona / lead | Git state | Lifecycle |
|---|---|---|---|---|
| `.00` | Long-lived HIL workbench and project-activity plane | `lead-engineer` with `hil-assistant` persona; full AgenticTeam | Linked worktree of `.01` on `workspace/owner`; customer repos cloned inside and gitignored by `.01` | Long-lived, locked, never torn down |
| `.01` | Management repo / top agent bench | `lead-engineer` (adopter) or `baseline-steward` persona (framework); full AgenticTeam | Git root; owns task queue, branches, worktrees, remotes, push | Long-lived, locked, never torn down |
| `.02+` | Ticket/branch-scoped workbenches | `lead-engineer` bench lead with full AgenticTeam | Linked worktrees of `.01` on per-ticket branches | Ephemeral until task complete; branch remains durable |

**Key rule:** only `.01` provisions/scales benches and administers Git. A bench
lead orchestrates its own AgenticTeam inside its bench but does not create
benches or manage worktrees/branches/remotes/merges/pushes. `.00` requests for
additional HIL-assisted workbenches go through `.01` Lead-Engineer.

---

## 2. Workbench Teams and Scaling

Every bench is provisioned as a complete team around one task/activity:
bench lead + AgenticTeam (specialists from `.agents/` and generated adapters).

- **`.01` scale-out:** `.01` may provision parallel `.02+` workbenches on
  separate ticket branches; each has its own lead and AgenticTeam.
- **`.00` HIL-assisted scale-out:** the `.00` Lead-Engineer asks `.01` for
  another workbench to support a concurrent HIL activity. `.01` records the
  request in the ticket/branch flow and provisions the next free bench.
- **Inside a bench:** bench leads may orchestrate additional agents/skills in
  their active bench; no bench scales out more benches or manages Git.
- POC, COA, R&D, operational, and delivery work are ordinary task types under
  the workbench model. There is no separate `_poc/` lifecycle.

---

## 3. Task and Branch Lifecycle

```mermaid
flowchart TD
    A[backlog] --> B[ready]
    B --> C[claimed / bench provisioned by .01]
    C --> D[in_progress on bench branch]
    D --> E[branch_ready - relayed to .01]
    E --> F[HIL review]
    F -->|LGTM| G[accepted]
    G --> H[.01 reconciles/integrates into the repository integration branch]
    H --> I[decommission workbench with HIL auth]
    I --> J[branch remains durable]
```

- HIL gates: merge to the integration/release branch through the HIL-owned PR flow,
  push when a remote exists, worktree teardown, external-facing actions, and `.00`
  modification.
- Local Git is initialized at adoption; remote is optional and HIL-decided. In this
  framework `dev` is the integration branch and `main` is the curated release baseline
  (ADR-0026); adopter projects use their chosen integration branch.
- `.01` updates worktrees needing the latest commit (including `.00`) when
  directed, preserving untracked customer repos and overlays.

---

## 4. Agent Roster and Personae

`lead-engineer` is the canonical lead agent role across benches. Personae are
context overlays, not separate command authorities:

| Role | Kind | Scope |
|---|---|---|
| `lead-engineer` | canonical lead agent | Bench coordination, task queue, local team orchestration |
| `baseline-steward` | framework `.01` persona | Framework governance, versioning, release gate |
| `hil-assistant` | `.00` persona | HIL-proximate `.00` workbench collaborator |
| `attendant` | retired legacy alias | Compatibility only; use `.00` Lead-Engineer |
| `orchestrator` | subagent | Routing plans only |
| `docs-engineer` / `docs-reviewer` | subagent pair | Authoring / evaluator gate |
| `code-reviewer` | subagent | Code review gate |
| `security-engineer` / `security-reviewer` | subagent pair | Security controls / evaluator gate |
| `ops-engineer` | subagent | Scripts and automation |
| `ai-engineer` | subagent | Agent configuration and MCP |
| `release-engineer` | subagent | Tactical release execution |
| `ux-engineer`, `azure-cloud-engineer`, `aws-architect`, `infra-engineer` | subagent | Domain specialists |

**Delegation and skill protocol:** leads delegate before task work using the
runtime subagent mechanism and load matching skills before starting a task. If
the runtime cannot spawn the required agent, the lead surfaces the capability
gap rather than silently self-executing.

---

## Related

- [AgenticCore Specification](../../../AGENTICCORE_SPEC.md)
- [Bench Model](../../../management/architecture/bench/bench-model.md)
- [Agentic Workflow Overview](../../../management/architecture/workflow/agentic-workflow-overview.md)
- [Agent Roster](../../../management/agentic/roster/agent-roster.md)
- [ADR-0050: Harness Command Structure, Workbench Authority, and Agent Persona Model](../../governance/decisions/adr-0050-harness-command-structure-workbench-authority.md)
- [ADR-0051: Workbench Provisioning, Branch Retention, and Git Reconciliation](../../governance/decisions/adr-0051-workbench-provisioning-branch-retention-git-reconciliation.md)
