---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Architecture
purpose: Agent capability maturity rubric (ADR-0037)
---

# Agent Capability Maturity Rubric

> Decision basis: [ADR-0037](../governance/decisions/adr-0037-agentic-operations-framework.md).
> Encoded machine-checked in each Prompt IR (`.agents/ir/<role>.yaml`) via
> `maturity_level` and `scope`, enforced fail-closed by `tests/test_maturity_rubric.py`.

The rubric describes an agent's capability in terms of **three orthogonal axes**:

| Axis | Meaning | Values |
|---|---|---|
| **Level** | Capability *technique* - what the agent can do | L0-L4 |
| **Scope** | Management/coordination tier - how much of the world it owns | `program` / `project` / `routing-planning` / `worker` |
| **Autonomy** | What it may self-direct (a separate property, encoded in permission posture + Pattern A/W/H semantics, not a level) | e.g. verdict-only, HIL-directed, autonomous-within-task |

**Scale is orthogonal to level.** Coordinating 4 vs 16 specialist agents is the
same L3 technique; it only changes scope, not the level.

## Levels

| Level | Name | Capability |
|---|---|---|
| L0 | Core Reasoning System | Single model call, no tools; context-only answers |
| L1 | Connected Problem-Solver | Model + tools; single-step think→act→observe; **no planning**; the goal is decomposed externally |
| L2 | Strategic Problem-Solver | Model + tools + **planning**: decomposes multi-step goals, keeps intermediate state, verifies outcomes |
| L3 | Collaborative Multi-Agent System | Supervisor routes to specialists and reconciles results |
| L4 | Self-Evolving System | Identifies capability gaps and creates/modifies its own tools or context strategies |

## Settled mapping (ADR-0037, personas per ADR-0050)

`lead-engineer` is the canonical lead agent role at every bench. `baseline-steward`
and `hil-assistant` are bench-context persona overlays, not separate command
authorities; runtime compatibility IDs may still exist in `.agents/ir/` and generated
adapters. `attendant` is a retired legacy alias.

| Role | Level | Scope |
|---|---|---|
| `lead-engineer` | L3 | program (canonical lead role); bench leads orchestrate local AgenticTeams |
| `baseline-steward` (framework `.01` persona overlay) | L3 | program (framework layer) |
| `orchestrator` | L3 | routing-planning (subordinate; read-only `ROUTING_PLAN`) |
| `docs-reviewer` | L1 | worker |
| `code-reviewer` | L1 | worker |
| `ux-engineer` | L1 | worker |
| `security-reviewer` | L2 | worker (multi-tier, stateful ledger) |
| `docs-engineer` | L2 | worker |
| `ops-engineer` | L2 | worker |
| `ai-engineer` | L2 | worker |
| `infra-engineer` | L2 | worker |
| `azure-cloud-engineer` | L2 | worker |
| `aws-architect` | L2 | worker |
| `security-engineer` | L2 | worker |
| `release-engineer` | L2 | worker |
| `attendant` | L2 | worker (retired legacy Pattern W alias) |
| `hil-assistant` (`.00` persona overlay) | L2 | worker (HIL-directed) |

## Delineation rules

- **L1 vs L2:** L1 = single-pass, no planning, goal decomposed by a human
  (lead/HIL); L2 = the agent produces its own plan, holds intermediate state, and
  verifies its own outcomes.
- **Level vs Autonomy:** "can plan" (L2) is not the same as "may act autonomously."
  `hil-assistant` is L2 technique and HIL-directed in the `.00` workbench; when
  executing HIL-directed work it still follows the Lead-Engineer delegation and
  skill-first protocol (ADR-0053).
- **Owner/gate vs executor recurrence:** `lead-engineer`→`orchestrator`,
  `baseline-steward`→`release-engineer`, implementer→evaluator. The owner/gate and
  evaluator roles are L3/L1 accordingly, not duplicate executors.

## Progression

Level progression is a **governed decision owned by `lead-engineer`**. An agent
advances a level only when it satisfies the level's explicit diagnostic criteria;
roles are re-evaluated on roster change, not silently assumed. The
"graduate the orchestrator toward program scope" path maps to ADR-0008's
**behavior-based deprecation** (gap-ticket rate reaches zero across sustained
sessions before the lead-engineer retires its inline routing).
