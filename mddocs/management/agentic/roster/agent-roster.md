---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Agent roster and persona model for the harness agentic team
---

# Agent Roster

The source of truth is `.agents/_meta.yaml` (metadata) and `.agents/<agent>.md`
(body). Generated adapters are `.opencode/agents/` and `.codex/agents/`; root
`AGENTS.md` is the Codex-loaded copy of `AGENT.md`. Never hand-edit generated
files. The normative model is `mddocs/AGENTICCORE_SPEC.md`; ADRs are decision
authority.

---

## Lead Agent and Personae

`lead-engineer` is the canonical lead agent role at every bench. Personae are
bench-context overlays, not independent command authorities:

| Lead agent / persona | Layer / plane | Scope |
|---|---|---|
| `lead-engineer` | `.01` adopter project and `.02+` bench leads | Management plane, task queue, bench lifecycle, local AgenticTeam orchestration |
| `baseline-steward` persona | framework `.01` | Framework governance, versioning, scrubbing, release gate; overlay on `lead-engineer` |
| `hil-assistant` persona | `.00` HIL workbench | HIL-proximate `.00` collaborator, daily HIL activity, HIL-assisted workbench requests through `.01` |
| `attendant` | retired legacy alias | Compatibility only; use `.00` Lead-Engineer / `hil-assistant` |

`.01` Lead-Engineer is the top agent under the HIL and owns `.01` coordination,
`.00`/`.02+` bench orchestration/management, task queue, and Git/worktree
authority. Personae do not change that authority.

## Specialist Subagents

Invoked by the bench lead inside the active bench. Authorities are bounded:
implementers write, evaluators verdict-only.

| Agent | Model tier | Default OpenCode permission | Invoked for |
|---|---|---|---|
| `orchestrator` | opus | bash: `deny` · edit: `deny` | Routing / subagent dispatch (plan only) |
| `docs-engineer` | sonnet | bash: `deny` · edit: `allow` | mddocs: runbooks, ADRs, documentation |
| `docs-reviewer` | haiku | bash: `allow` · edit: `deny` | Docs quality gate (verdict only) |
| `code-reviewer` | sonnet | bash: `deny` · edit: `deny` | Code quality gate (verdict only) |
| `ops-engineer` | sonnet | bash: `ask` · edit: `allow` | Scripts, automation, dev tooling |
| `ai-engineer` | opus | bash: `ask` · edit: `allow` | Agent config, MCP servers, workflow integration |
| `release-engineer` | sonnet | bash: `ask` · edit: `allow` | CI/CD and tactical release execution |
| `security-engineer` | opus | bash: `ask` · edit: `allow` | Security controls, hooks, content inspection |
| `security-reviewer` | opus | bash: `deny` · edit: `deny` | Adversarial security review (verdict only) |
| `infra-engineer` | opus | bash: `ask` · edit: `allow` | Infrastructure, IaC, networking |
| `azure-cloud-engineer` | opus | bash: `ask` · edit: `allow` | Azure cloud architecture, compliance |
| `aws-architect` | opus | bash: `ask` · edit: `allow` | AWS architecture, GovCloud, Zero Trust, SRE |
| `ux-engineer` | sonnet | *(defaults)* | UI/UX, information architecture, accessibility |

> `docs-reviewer`/`code-reviewer`/`security-reviewer`/`orchestrator` are
> evaluative/planning only and never edit. In OpenCode, per-agent permissions
> enforce this. Codex custom agents inherit parent permissions and cannot
> override them in TOML; use a separate read-only Codex session/wrapper where
> hard isolation is required (ADR-0053).

## How to Invoke

- **Leads/personae:** HIL starts `.01` (framework `baseline-steward` persona or
  adopter `lead-engineer` persona) or `.00` (`hil-assistant` persona on the
  canonical `lead-engineer` agent). `.01` Lead-Engineer provisions `.02+`
  bench teams and coordinates `.00`/`.02+`.
- **Delegation:** the lead delegates before task work using the runtime subagent
  mechanism with the named specialist. If the runtime cannot spawn the required
  agent, the lead surfaces the capability gap.
- **Skills:** check/load matching `SKILL.md` before starting a task
  (`ac-nav`, `ac-release`, `ac-project-context-migration`, adopter skills).
- **AgenticTeam per bench:** every bench is provisioned as a complete team around
  one task/activity. Bench leads orchestrate local agents/skills but do not
  create new benches or manage Git.

## How to Change

1. Edit `.agents/_meta.yaml` and `.agents/<name>.md` (or persona/template doc).
2. Run `.agents/sync-agents.sh` to regenerate `.opencode/agents/`,
   `.codex/agents/`, and root `AGENTS.md`.
3. Verify generated files load in the pinned OpenCode/Codex versions.
4. Update `mddocs/AGENTICCORE_SPEC.md` and derived docs in the same PR.

See [Agent Authoring Workflow](../procedures/agent-authoring-workflow.md) and
[Sync Agent Definitions](../procedures/sync-agent-definitions.md).

---

## Related

- [AgenticCore Specification](../../../AGENTICCORE_SPEC.md)
- [Visual Overview](../../reference/adoption/visual-overview.md)
- [Agentic Workflow Overview](../../architecture/workflow/agentic-workflow-overview.md)
- [Shared Agent Context](../context/shared-context.md)
- [ADR-0050](../../governance/decisions/adr-0050-harness-command-structure-workbench-authority.md)
- [ADR-0053](../../governance/decisions/adr-0053-codex-agent-runtime-wiring-parity.md)
