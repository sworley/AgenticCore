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
│   ├── docs-engineer.md
│   ├── lead-engineer.md
│   ├── ops-engineer.md
│   ├── orchestrator.md
│   ├── release-engineer.md
│   ├── security-engineer.md
│   ├── security-reviewer.md
│   └── sync-agents.sh               Generates tool-specific agent files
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
│   ├── adr/                         Architectural Decision Records
│   ├── management/                  Primary taxonomy home (adoption, reference, procedures)
│   └── operations/runbooks/         Operational procedures (transitional stubs)
│
├── _config/                         Tracked AGENT.md recovery archive
│   ├── README.md
│   └── repos-AGENT.md
│
└── _oob/                            Out-of-band scratch (tracked for audit)
```

## Key Conventions

- `mddocs/` is the single source of truth for all documentation
- `.agents/` is the canonical source for agent definitions - never hand-edit `.opencode/agents/`, `.codex/agents/`, or `AGENTS.md` directly; run `sync-agents.sh`
- ADRs are the decision authority; `mddocs/AGENTICCORE_SPEC.md` is the synchronized normative reference; all other docs derive from it
- `tasks.yaml` is owned exclusively by the lead-engineer (`.01`)
- `.core/work/` holds session state and working files - `session-state-*.md` notes are machine-local (gitignored, never committed); land tracked artifacts (e.g. `mddocs/`, `tasks.yaml`) to `dev` at close
- `_oob/` captures orphaned artifacts - never silently ignore untracked files
