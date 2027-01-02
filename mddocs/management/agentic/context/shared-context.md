---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Shared agent context file
---

# Shared Agent Context

**Last Updated:** 2026-12-31

## Overview

The shared context file is a vendor-neutral markdown quick reference that every
agent reads at session start. It summarizes the command structure, bench model,
agent/persona roster, key paths, and environment without duplicating the full
specification. The normative specification is `mddocs/AGENTICCORE_SPEC.md`
(derived from the ADRs); `.core/agents/_context.md` is the populated quick
reference and must be updated when the spec/ADRs change (ADR-0052).

## Files

| Path | Purpose |
|------|---------|
| `.core/agents/_context.md` | Populated shared context / quick reference |
| `.agents/bootstrap/project-context.md.template` | Blank template for a new project |

## What the Context File Contains

| Section | Purpose |
|---------|---------|
| **Identity** | Project name, purpose, spec/ADR authority pointers |
| **Command and Bench Model** | HIL ownership, `.01` top authority, `.00`/`.02+` benches, Git/worktree authority |
| **Agent Roster** | Canonical lead-engineer agent, personae, specialist subagents |
| **Delegation and Skill Protocol** | Mandatory delegation, skill-first, evaluator roles |
| **Environment** | Supported runtimes, canonical/generated agent paths, MCP, credentials |
| **Key Paths** | Spec, ADRs, invariants, context, task queue, bench registry |

## Setting Up the Shared Context for a New Project

1. Copy the template to `.core/agents/_context.md` in the target project.
2. Fill in the `{{PLACEHOLDER}}` fields.
3. Keep the roster/persona model aligned with the spec and ADRs.
4. Commit the populated file before the first agentic session.

## How Agents Read the Context File

- OpenCode loads it through the instructions chain; Codex receives the full root
  `AGENTS.md` (synchronized from `AGENT.md`) plus the shared context references.
- Lead agents and specialists must read `.core/agents/_context.md` before taking
  action; the file reinforces the ADR/spec model and is not an independent
  governing authority.
- Codex `AGENTS.md` is generated from `AGENT.md` by `sync-agents.sh` and
  refreshed by adopter export; it is not a bare pointer.

## AC Framework Reference Context

`.core/agents/_context.md` serves as both the framework's populated quick
reference and the example adopters inspect.

## Related

- [Runbook: Configure Agent Namespace](../procedures/configure-agents.md)
- [Agent Authoring Workflow](../procedures/agent-authoring-workflow.md)
- [ADR-0009: Agent Portability Model](../../../adr/adr-0009-agent-portability-model.md)
- [ADR-0052: Documentation Authority and Specification Synchronization](../../governance/decisions/adr-0052-documentation-authority-specification-sync.md)
- `.core/agents/_context.md`
