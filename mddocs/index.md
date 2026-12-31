# AgenticCore - Portable Agentic Framework

**AgenticCore** is a portable, documentation-first, open-source harness for
orchestrating tool-use AI agents in a team-based architecture. It is designed
for developers, DevOps, and Site Reliability Engineers building agentic workflows.

## Purpose

This repository provides:

- A **reusable agentic workflow model** based on a git-worktree bench hierarchy
- A **documentation-first discipline** maintained entirely through mdBook
- **Sanitized, portable patterns** for project onboarding, initialization, and agentic operation
- **Automation scripts** with companion runbooks for every operational procedure

## Core Principles

| Principle | Implementation |
|---|---|
| Documentation-first | All decisions, workflows, and procedures live in `mddocs/`; authority is ADRs > synchronized spec > derived docs (ADR-0052) |
| Agentic portability | Canonical agent definitions in `.agents/`; generated OpenCode/Codex adapters |
| Namespace separation | `.00` (HIL) / `.01` (lead-engineer) / `.02`+ (ephemeral workers) |
| HIL acceptance gate | No merge, push, or external action without explicit human approval |
| Minimal viable config | Lean, auditable, no project-specific bleed |

## Quick Start

```sh
# Clone and enter the repository
git clone https://git.example.com/example-group/AgenticCore.git
cd AgenticCore

# Copy and configure credential injection
cp .envrc.template .envrc
# Edit .envrc to wire your credential store

# Allow direnv
direnv allow

# Build the documentation
mdbook build mddocs/
mdbook serve mddocs/
```

## Repository Map

```
AgenticCore/
├── AGENT.md                  # Root instruction - session rules and persona
├── AGENTS.md                 # Codex-loaded synchronized copy of AGENT.md
├── PROCESS.md                # Canonical workflow, roles, and governance
├── opencode.json             # OpenCode configuration (MCP + permissions)
├── tasks.yaml                # Task queue (lead-engineer only writes here)
├── bench-registry.yaml       # Bench state registry
├── .agents/                  # Canonical agent definition source
├── .core/                    # Governance + enforcement layer
│   ├── Core.md               # Instruction contract (session checklists, standing rules)
│   ├── invariants.md         # Absolute prohibitions - loaded by every agent
│   ├── hooks/                # Enforcement scripts
│   ├── scripts/              # Environment + hook tooling
│   ├── bootstrap/            # Bench/project bootstrap templates
│   ├── agents/               # Shared agent context
│   └── work/                 # Task queue and session state
├── .opencode/                # OpenCode adapter config, agents (generated), plugins
├── .codex/                   # Codex adapter agents (generated) + gitignored config
├── mddocs/                   # All documentation (mdBook site)
│   ├── AGENTICCORE_SPEC.md   # Synchronized normative specification derived from ADRs
│   ├── adr/                  # Historical ADRs (ADR-0000 through ADR-0028)
│   ├── management/           # Active taxonomy home; governance/decisions = active ADRs
│   └── scripts/              # POSIX-compliant automation scripts
└── mcp/                      # MCP server implementations
```

## Navigation

- New to the project? Start with [Getting Started](management/reference/adoption/getting-started.md)
- Understanding the workflow? See [Agentic Workflow Overview](management/architecture/workflow/agentic-workflow-overview.md)
- Architecture decisions: [Active ADR Index](management/governance/decisions/index.md) (historical: [ADR Index](adr/index.md))
- Operational procedures: [Procedures](management/agentic/procedures/README.md)
