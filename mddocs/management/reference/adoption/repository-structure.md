---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Reference
purpose: Annotated repository layout and directory reference
---

# Repository Structure

```
AgenticCore/
│
├── AGENT.md                        Root operational persona / canonical instructions
├── AGENTS.md                       Codex-loaded synchronized copy of AGENT.md
├── PROCESS.md                       Canonical workflow, roles, governance
├── opencode.json                    OpenCode tool configuration
├── tasks.yaml                       Task queue - lead-engineer is sole writer
├── .gitignore
├── .envrc.template                  Credential injection template
│
├── .agents/                         Canonical agent source definitions
│   ├── _meta.yaml                   Agent registry metadata
│   ├── ai-engineer.md
│   ├── baseline-steward.md
│   ├── hil-assistant.md
│   ├── lead-engineer.md
│   ├── docs-engineer.md
│   ├── ops-engineer.md
│   ├── orchestrator.md
│   ├── release-engineer.md
│   ├── security-engineer.md
│   ├── security-reviewer.md
│   ├── skills/                      Shared tool-neutral skills (SKILL.md)
│   └── sync-agents.sh               Generates tool-specific agent files + AGENTS.md
│
├── .opencode/                       OpenCode-specific configuration
│   ├── commit-push-gate.md          Commit/push acceptance gate instructions
│   ├── agents/                      Auto-generated from .agents/
│   └── plugins/
│       └── session-close-reminder.ts
│
├── .codex/                          Codex adapter surface
│   ├── agents/                      Auto-generated from .agents/
│   ├── config.toml                  Generated MCP + agents config (gitignored at adoption)
│   └── README.md                    Generated Codex adapter guide
│
├── .core/work/                           Working files (README tracked; local notes gitignored)
│   ├── README.md                    Task queue / session-state schema reference (tracked)
│   ├── relay-pending.md             Cross-bench relay queue (bench-local, gitignored)
│   └── session-state-<date>.md     Session memory files (machine-local, gitignored - never commit)
│
├── mddocs/scripts/                  Automation scripts (collocated with docs)
│   ├── bench-status.sh              Show all worktree states
│   ├── check-env.sh                 Validate developer environment
│   ├── provision-bench.sh           Provision an ephemeral worker bench
│   └── check-worktree-hygiene.sh   Verify all worktrees are clean
│
├── mddocs/                          All documentation (mdBook source)
│   ├── book.toml                    mdBook configuration
│   ├── SUMMARY.md                   Table of contents
│   ├── index.md                     Home page
│   ├── backlog.md                   Human-readable task backlog mirror
│   ├── mermaid.min.js               Mermaid diagram support
│   ├── mermaid-init.js
│   ├── adr/                         Historical ADRs (ADR-0000 through ADR-0028)
│   ├── management/                  Primary taxonomy home (adoption, reference, procedures)
│   │   └── governance/decisions/    Active ADRs (ADR-0029 onward), index, supersession ledger
│   └── operations/runbooks/         Compatibility redirects to management/agentic/procedures/
│
├── _config/                         Tracked AGENT.md recovery archive
│   ├── README.md
│   └── repos-AGENT.md
│
└── _oob/                            Out-of-band scratch (tracked for audit)
```

## Key Conventions

- `mddocs/` is the mdBook documentation hub; documentation authority is ADRs > synchronized `mddocs/AGENTICCORE_SPEC.md` > all other `.md` docs (ADR-0052)
- `.agents/` is the canonical source for agent definitions - never hand-edit `.opencode/agents/`, `.codex/agents/`, or `AGENTS.md` directly; run `.agents/sync-agents.sh`
- ADRs are the decision authority (active new records under `mddocs/management/governance/decisions/`; historical ADR-0000 through ADR-0028 under `mddocs/adr/`); `mddocs/AGENTICCORE_SPEC.md` is the synchronized normative reference; all other docs derive from it
- `tasks.yaml` is owned exclusively by the `.01` lead-engineer; `bench-registry.yaml` is the durable bench provenance record
- `.core/work/` holds session-state notes - `session-state-*.md` notes are machine-local (gitignored, never committed); reconcile tracked artifacts through `.01` and the HIL-owned PR flow
- Bench branches remain durable after worktree teardown; only `.01` provisions/scales benches and administers Git/worktrees/remotes; a remote is optional and HIL-decided (ADR-0050/ADR-0051)
- `_oob/` captures orphaned artifacts - never silently ignore untracked files
