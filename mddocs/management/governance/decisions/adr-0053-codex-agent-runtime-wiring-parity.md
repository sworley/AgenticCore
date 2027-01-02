---
category: Governance
---

# ADR-0053: Codex Agent Runtime Wiring and Delegation Parity

**Date:** 2026-12-31
**Status:** accepted
**Supersedes:** -
**Superseded by:** -

## Context

The Codex adapter generated valid `.codex/agents/*.toml` files and MCP config,
but runtime behavior diverged from OpenCode:

- root `AGENTS.md` was only a pointer to `AGENT.md`, while Codex reads
  `AGENTS.md` as its project instruction file and does not automatically load
  an arbitrary referenced file as an instruction list;
- the adopter root `AGENT.md` omitted the Lead-Engineer delegation model that
  `.agents/lead-engineer.md` carried;
- Codex spawns subagents only when explicitly requested or when applicable
  `AGENTS.md` / skill instructions tell it to; custom agent descriptions do not
  trigger autonomous delegation;
- no mandatory skill-first instruction existed in the Lead-Engineer or root
  agent context, so skills were used only when the HIL explicitly asked;
- Codex custom agents inherit the parent session's permissions and cannot
  override OpenCode's per-agent `mode`/`permission` restrictions (notably
  evaluator-only and orchestrator roles);
- `tool-adapter.sh --tool codex` did not regenerate `.codex/agents` from the
  canonical `.agents/` source.

## Decision

### D1 - Codex receives full operational instructions through AGENTS.md

- Root `AGENTS.md` is the Codex-loaded instruction surface, generated from the
  canonical `AGENT.md` at sync/adoption time (or containing the complete
  operational instruction set, not a bare pointer).
- It carries the lead-engineer/bench persona/scope, security policy, process
  references, invariants, and the delegation/skill protocol required for Codex
  sessions.
- Adopter export regenerates `AGENTS.md` from the adopter root `AGENT.md` after
  replacing it, so framework instructions do not leak into adopter targets.

### D2 - Mandatory delegation and skill-first protocol

- The canonical Lead-Engineer instructions require delegation before task work:
  spawn the named custom agent/bench team for the matching specialist; use the
  runtime subagent mechanism; if the runtime cannot spawn the required agent,
  surface the capability gap instead of silently self-executing.
- `.agents/lead-engineer.md`, the adopter root template, and the synchronized
  root `AGENTS.md` include the concrete routing table for `docs-engineer`,
  `docs-reviewer`, `code-reviewer`, `security-reviewer`, `ops-engineer`,
  `release-engineer`, `orchestrator`, and cloud/infra specialists.
- A skill-first rule requires checking/loading matching skills before starting a
  task (`ac-nav`, `ac-release`, `ac-project-context-migration`, and adopter
  skills); Codex receives this through AGENTS.md and skill metadata; OpenCode
  receives it through its instructions and skill tool.

### D3 - Codex adapter generation and drift checks

- `tool-adapter.sh --tool codex` regenerates `.codex/agents/*.toml` via
  `.agents/sync-agents.sh` and regenerates `.codex/config.toml` from
  `mcp/manifest.json`, same as the OpenCode adapter surface.
- `.codex/config.toml` includes the subagent enablement/concurrency settings
  used by the harness (agents enabled, bounded concurrent threads).
- `sync-agents.sh` writes the Codex-loaded `AGENTS.md` from the canonical
  `AGENT.md` (and adopter export refreshes it); tests verify drift.

### D4 - Permission and gate parity limitation

- OpenCode enforces per-agent `mode`/`permission` for lead, evaluator, and
  orchestrator roles. Codex custom agents inherit the parent session's sandbox
  and approval policy and cannot override them in the agent TOML.
- Codex evaluator and orchestrator roles are therefore **instruction-only** for
  edit/bash restrictions unless the HIL runs them in a separate read-only
  Codex session or wrapper. This is the supported parity boundary for Codex,
  not a silent equivalence.
- The `approve_finding_update` HIL-only restriction remains enforced in the
  OpenCode adapter; Codex must run the review/gate flow with HIL server-side
  controls or a restricted session. This limitation is documented in
  `tooling-contract.md` and `.codex/README.md`.
- Harness agent instructions still require evaluator agents not to edit files;
  Codex operators must enforce read-only posture through separate sandboxed
  sessions where hard isolation is required.

### D5 - Skills discovery

- `.agents/skills` is the shared Agent Skills path for both OpenCode and current
  Codex. No per-tool skills mirror is created.
- The adapter documents the minimum Codex version supported for `.agents/skills`
  discovery and skill metadata visibility; operators should verify `/skills`
  in the pinned Codex version.

## Consequences

**Positive:**

- Codex sessions receive the same command/delegation/skill intent as OpenCode
  sessions, reducing Lead-Engineer-only behavior.
- Adapter drift is prevented by regenerating Codex agents/AGENTS.md from
  canonical sources.
- The Codex permission limitation is explicit rather than implied.

**Negative / Trade-offs:**

- Codex evaluator/orchestrator hard read-only enforcement requires a separate
  sandboxed session/wrapper; TOML instructions alone cannot enforce it.
- Regenerating AGENTS.md duplicates the current AGENT.md content; tests enforce
  consistency and adopter export refreshes it.

**Neutral:**

- MCP manifest wiring from ADR-0047 remains unchanged; this ADR covers agent
  instructions, delegation, skills, and adapter generation.

## Implementation Notes

- `mddocs/scripts/sync-agents.sh`, `mddocs/scripts/setup/tool-adapter.sh`,
  `mddocs/scripts/export-framework.sh`, and `mcp/mcp-config.py` implement the
  adapter generation changes.
- `tests/test_spec_sync.py` and adapter tests verify AGENTS.md, Codex agent
  sync, config generation, and spec drift.

## Related

- [ADR-0047: MCP Server Manifest and Portable Per-Runtime Wiring](adr-0047-mcp-manifest-portable-codex-wiring.md)
- [ADR-0050: Harness Command Structure, Workbench Authority, and Agent Persona Model](adr-0050-harness-command-structure-workbench-authority.md)
- [ADR-0052: Documentation Authority and Specification Synchronization](adr-0052-documentation-authority-specification-sync.md)
- [Tooling Contract](../../../management/tooling/tooling-contract.md)
