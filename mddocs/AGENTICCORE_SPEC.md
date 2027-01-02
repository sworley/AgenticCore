---
document_type: spec
status: active
lifecycle: active
primary: true
domain: Management
purpose: Synchronized normative harness specification derived from the ADRs
---

# AgenticCore Specification

**Version:** v0.5
**Status:** active
**Authority:** ADRs are the collective decision authority. This specification is
the synchronized normative reference derived from the accepted ADRs; all other
documentation is derived from this specification. If this specification and an
ADR conflict, the ADR wins and this specification is corrected.

## 1. Identity and Authority

AgenticCore is a tool-agnostic, documentation-first harness for coordinating
human-in-the-loop (HIL) agentic work across Git-worktree benches. It provides
the structural scaffolding: benches, roles and personae, task queue, templates,
governance, MCP services, and runtime adapters. Agent runtimes and models remain
pluggable.

### 1.1 Documentation authority

1. **ADRs collectively are the decision authority.**
2. **`mddocs/AGENTICCORE_SPEC.md`** is the synchronized normative
   specification derived from the ADRs and is the quick-reference contract.
3. **All other `.md` documentation** (runbooks, procedures, references, agent
   context, templates) is derived from this specification.
4. Tickets are point-in-time work records; they do not override accepted ADRs.
5. On conflict: ADR wins, then this specification is corrected, then derived
   documentation is reconciled. See ADR-0052.

ADR evolution follows ADR-0035: released ADRs are not amended in place; a
successor ADR supersedes them by rewriting the decision concisely. The
supersession ledger is machine-checked.

## 2. Core Abstractions

| Abstraction | Definition |
|---|---|
| **ADR** | Architecture Decision Record. Durable decision authority. |
| **Specification** | `AGENTICCORE_SPEC.md`; derived normative contract. |
| **Bench** | A named Git worktree of the harness repository and its AgenticTeam. Benches are the isolation boundary for agent sessions. |
| **Agent** | A canonical role definition (`.agents/*.md` + `_meta.yaml`) with generated per-runtime adapters. |
| **Persona** | A bench-scoped mode of the canonical `lead-engineer` agent (for example `hil-assistant` in `.00` or `baseline-steward` in framework `.01`). |
| **AgenticTeam** | The complete bench team: bench lead plus specialist subagents orchestrated within that bench. |
| **Task** | A unit of work recorded in `tasks.yaml`, with lifecycle, acceptance criteria, branch, and bench assignment. |
| **Session** | One runtime session in one bench. |
| **HIL Gate** | Explicit human approval before work moves from branch-ready to accepted, merged, pushed, or external-facing. |
| **Workbench** | A bench provisioned for a task/activity; `.00` is long-lived, `.02+` are ephemeral. |

## 3. Command Structure and Bench Authority

### 3.1 Chain of command

- **HIL** owns the harness and is the final authority for approvals, merges,
  pushes (when a remote exists), teardown, and external actions.
- **`.01` Lead-Engineer** is the top agent under the HIL. It is responsible for
  the entire management level and project coordination for `<project>.01`, and
  coordinates `.00` and `.02+` bench orchestration and bench management.
- **`.00` Lead-Engineer** uses the `hil-assistant` persona and works directly
  with the HIL for the long-lived HIL workbench.
- **`.02+` bench leads** are subordinate to `.01` Lead-Engineer.
- Every bench lead other than `.01` coordinates upward through `.01`
  Lead-Engineer. `.00` requests are a HIL-assisted project-activity workflow
  through `.01`; they are not a separate POC lifecycle.

### 3.2 Agent versus persona

`lead-engineer` is the canonical lead agent role at every bench. Personae are
bench-context overlays, not independent authorities:

| Bench/context | Lead persona |
|---|---|
| Framework `.01` | `baseline-steward` |
| Adopter project `.01` | `lead-engineer` |
| `.00` HIL workbench | `hil-assistant` |
| `.02+` worker benches | `lead-engineer` |

Runtime adapters may retain persona-bound agent IDs for selector compatibility,
but they carry no independent command authority. `attendant` is retired; its
`.00` customer/project facilitation duties belong to the `.00` Lead-Engineer
under the `hil-assistant` persona. See ADR-0050.

### 3.3 AgenticTeam per bench

Every bench is provisioned as a complete team around a single task/activity
scope:

- a bench lead;
- the specialists needed for the activity (the AgenticTeam roster is available
  from the canonical `.agents/` definitions and generated adapters).

The bench lead orchestrates additional agents and skills inside its active
bench. A bench lead may not create or scale new benches, and may not manage Git
worktrees, refs, remotes, or merges. Only `.01` Lead-Engineer scales out benches
and owns Git administration.

### 3.4 Communication matrix

| Path | Purpose |
|---|---|
| HIL <-> `.01` Lead-Engineer | Tasking, approvals, merges, pushes, remote decisions, bench lifecycle, cross-bench decisions |
| HIL <-> `.00` Lead-Engineer (`hil-assistant`) | Direct `.00` workbench interaction, HIL task direction, daily activity |
| `.01` Lead-Engineer <-> `.00` Lead-Engineer | Cross-plane handoffs, `.00` workbench requests, branch reconciliation, `.00` refresh |
| `.01` Lead-Engineer <-> `.02+` bench leads | Task assignment, relay, status, integration |
| Bench lead <-> bench AgenticTeam | Local orchestration within the bench |

HIL traffic for formal tasking, merges, pushes, remotes, bench lifecycle, and
cross-bench decisions is routed through `.01` Lead-Engineer. Direct HIL
interaction with the `.00` local bench is the explicit exception; `.00` still
yields Git/worktree/remote/task-queue authority to `.01`.

## 4. Bench and Workbench Model

### 4.1 Namespaces

| Namespace | Role | Lifecycle | Git state |
|---|---|---|---|
| `.00` | Long-lived HIL workbench (`<project>.00`) | Long-lived; locked; never torn down | Linked worktree of `.01`; branch `workspace/owner`; customer repos cloned inside and gitignored by `.01` |
| `.01` | Management repo (`<project>.01`) | Long-lived; locked; never torn down | Git-initialized root; owns task queue, branches, worktrees, remote configuration, push |
| `.02+` | Ephemeral worker workbenches (`<project>.02`, `.03`, ...) | Until task complete, then decommissioned with HIL authorization | Linked worktrees of `.01`; per-ticket branch |

`.01` provisions all workbenches. `.00` and `.02+` are linked worktrees of the
`.01` repository, not independent repositories: their `.git` points into `.01`
worktree metadata. Agents in `.00`/`.02+` must yield bench and Git worktree
resolution to `.01`.

### 4.2 Workbench provisioning and branch retention

- Every bench is created through the ticket/branch process. `.01` Lead-Engineer
  is the sole writer of `tasks.yaml`.
- Standard `.02+` requests: `.01` picks the next free bench ID, creates the
  worktree and branch, registers it in `bench-registry.yaml`, and updates
  `tasks.yaml`.
- `.00` HIL-assisted requests: the `.00` Lead-Engineer asks `.01` for an
  additional workbench for another HIL activity. `.01` records/validates the
  ticket/branch request and provisions the next free bench.
- POC, COA, R&D, operational, and delivery work are ordinary task types under
  the `.00` workbench model; there is no separate `_poc/` lifecycle.
- When a workbench is decommissioned, its branch remains durable. The worktree
  is removed only with HIL authorization; the branch is retained.
- If the HIL determines a retained branch has value, `.01` integrates it into
  the repository integration branch under the applicable governance and approval
  rules (ADR-0051 uses the local authoritative `main` baseline; this framework's
  integration branch is `dev`, with curated releases on `main`, per ADR-0026).
  Unselected branches remain retained unless the HIL explicitly retires them.

### 4.3 Git and worktree authority

`.01` is the sole Git authority for:

- worktree add/remove/prune;
- branch create/switch/delete;
- merge/rebase/reset;
- tags and hooks;
- remote configuration and push.

Bench agents may commit on their assigned bench branch (for example
`workspace/owner` in `.00` or a ticket branch in `.02+`), but may not manage
worktrees, branches, remotes, merges, or pushes. HIL commits in `.00` on
`workspace/owner` are handed to `.01` for reconciliation.

`.01` reconciles a branch under HIL direction and applicable gates, integrates it
into the repository integration branch when approved and valuable, pushes if a
remote is configured and the HIL approves, and refreshes worktrees needing the
latest commit (including `.00`) only under explicit HIL direction where Invariant 7
applies. Refresh must preserve untracked customer repositories and overlay files;
never run `git clean -fdx` or an unreviewed destructive reset on `.00`.

### 4.4 Remote policy

Local Git is initialized at adoption and `main` is the local authoritative
branch (for this framework repository, `dev` is the integration branch and
`main` is the curated release baseline per ADR-0026). A remote is optional and
HIL-decided case by case; the harness does not require or enforce remote-backed
backup or reference links beyond initial Git setup. If configured, `.01` owns
remote configuration and push under HIL approval and sanctioned-remote boundary
rules.

## 5. Task Queue and Ticket Lifecycle

`tasks.yaml` is the tool-agnostic work queue; `.01` Lead-Engineer is the sole
writer. Bench leads cannot write `tasks.yaml`; they relay status and requests
through `relay-pending.md` or the `.00` request workflow.

Lifecycle:

```
backlog -> ready -> claimed -> in_progress -> branch_ready
        -> awaiting_user_review -> accepted -> merged -> released
```

- `accepted` requires explicit HIL approval; no agent may self-approve.
- `merged` records integration to the repository integration branch; framework
  release curation follows ADR-0026 where applicable.
- `released` is the framework terminal state: the ticket's commits were curated
  into a release and shipped to `main` under a tag (ADR-0026).
- `cancelled` is available at any stage, with the reason recorded in `note`
  (ADR-0046).
- `branch_ready` means artifacts are committed on the bench branch. A push is
  not a universal precondition: remote is optional, so ADR-0046's push step applies
  only when a remote is configured; push remains HIL-gated (ADR-0051).
- Every governed task records its authorizing ADR(s) in `adr:`.
- Bench leads cannot write `.01` or `tasks.yaml`; all cross-bench requests go
  through `.01` Lead-Engineer.

## 6. Agent Model and Tool Adapters

### 6.1 Canonical source

Canonical agent definitions live in `.agents/` (`<name>.md`, `_meta.yaml`,
`sync-agents.sh`). Generated adapters live in `.opencode/agents/` and
`.codex/agents/` and are never hand-edited. Skills are shared under
`.agents/skills/<skill>/SKILL.md`; both OpenCode and current Codex discover that
path directly.

### 6.2 Lead delegation and skill-first protocol

The Lead-Engineer and root agent instructions require:

- **Delegation before task work:** use the runtime subagent mechanism to spawn
  the named specialist/team matching the task (for example `docs-engineer`,
  `docs-reviewer`, `code-reviewer`, `security-reviewer`, `ops-engineer`,
  `release-engineer`, `orchestrator`, cloud/infra specialists). If the runtime
  cannot spawn the required agent, surface the capability gap instead of
  silently self-executing.
- **Skill-first:** check available skills before starting a task and load the
  matching `SKILL.md` (for example `ac-nav`, `ac-release`,
  `ac-project-context-migration`, and adopter skills).
- **Orchestrator:** use `orchestrator` for multi-specialist or ambiguous
  routing; lead validates the `ROUTING_PLAN` assertions before executing.
- Evaluator roles (`docs-reviewer`, `code-reviewer`, `security-reviewer`,
  `orchestrator`) are verdict-only and never modify files; implementers apply
  fixes.

### 6.3 OpenCode adapter

`opencode.json` sets the default primary agent to `lead-engineer` and explicitly
loads the root operational instructions and policies. Per-agent `mode` and
`permission` blocks enforce role restrictions for OpenCode sessions. MCP
servers are rendered from `mcp/manifest.json` by `mcp/mcp-config.py`.

### 6.4 Codex adapter

- Root `AGENTS.md` is the Codex-loaded instruction surface and is generated from
  the canonical `AGENT.md` at sync/adoption time; it is not a bare pointer.
- `.codex/agents/*.toml` are generated from `.agents/` by `sync-agents.sh` and
  regenerated by `tool-adapter.sh --tool codex`.
- `.codex/config.toml` is generated from `mcp/manifest.json` with workspace-
  relative MCP paths and no explicit server `cwd`; it enables subagents with a
  bounded concurrent-thread setting.
- Codex spawns subagents only when explicitly instructed or when AGENTS.md or a
  skill instructs it; the Lead-Engineer protocol above is therefore mandatory
  in AGENTS.md with concrete agent names and skill-first wording.
- Codex custom agents inherit the parent session's sandbox/approval policy and
  cannot override per-agent permissions in TOML. Evaluator/orchestrator
  restrictions are instruction-only for Codex unless run in a separate
  read-only session or wrapper. The HIL-only `approve_finding_update` grant is
  enforced in OpenCode; Codex must use restricted sessions/server-side controls
  where hard enforcement is required. See ADR-0053.
- Verify `/skills` and `/subagents` against the pinned Codex version.

## 7. Documentation, Policies, and HIL Discipline

- Security policy is single-sourced in `.agents/_security-policy.md` and
  distributed into `AGENT.md`, `AGENTS.md`, and adapter policy files.
- Docs policy is single-sourced in `.agents/_docs-policy.md` and distributed
  into authoring/lead instructions.
- `.core/invariants.md` holds absolute prohibitions and the informed-HIL-override
  boundary.
- `.core/agents/_context.md` is the short-form quick reference for agents and
  the HIL; it must align with this specification.
- Two-role gate model: implementers write; evaluator roles produce verdicts and
  log findings in the review ledgers. No agent may self-approve work.
- Reviewer verdicts are `APPROVED`, `APPROVED WITH NOTES`, or `BLOCKED`.
  Evaluator findings are recorded before the reviewer session exits.
- The HIL is the sole authority for ADR acceptance, merges, pushes, teardown,
  `.00` modification, external actions, and overrides recorded under ADR-0024.

## 8. Scope Boundaries

| Concern | Owner | Relationship to AgenticCore |
|---|---|---|
| LLM inference provider | External infrastructure | Not provided; consumed via runtime configuration |
| CI/CD and deployment | Adopting repository / infrastructure | Outside the harness |
| Git hosting | Optional, HIL-decided | Local Git is the baseline; remote optional |
| Backup / storage / K8s | External infrastructure | Outside the harness |
| Identity / HBAC / secrets store | External infrastructure | Runtime/infrastructure concern |
| Specific task implementations | Project/bench team | Harness defines structure, not task content |

AgenticCore's boundary is the harness itself: agent definitions, bench/worktree
model, task queue, synchronization layer, specification, and HIL discipline.
Expected external content still passes the security content-inspection gate and
the sanctioned-remote trust-boundary rules.

## 9. ADR Schema and Governing ADRs

ADRs live in `mddocs/management/governance/decisions/` (forward-only, ADR-0029
onward) and `mddocs/adr/` (historical ADR-0000-0028, canonical historical
record). Active index: `mddocs/management/governance/decisions/index.md`.
Supersession is recorded in
`mddocs/management/governance/decisions/supersession-ledger.yaml` and validated
by `reconcile-metadata-registry.py`. ADR-0035 requires forward-only supersession
and never permits in-place amendment of released ADRs.

The active index is authoritative; current active governing ADRs include:

- ADR-0029 - documentation and knowledge taxonomy
- ADR-0031 - project contexts and CTX identifiers
- ADR-0035 - ADR evolution and supersession
- ADR-0036 - branch-protection rulesets
- ADR-0042 - plane separation and trust-boundary content privacy
- ADR-0043 - adopter-facing tooling and runtime-context boundary control
- ADR-0044 - project-context assurance/certification
- ADR-0045 - workspace root, scratch space, and workbench teardown
- ADR-0046 - session state and working-files contract
- ADR-0047 - MCP manifest and portable per-runtime wiring
- ADR-0048 - adoption-time HIL workspace provisioning and upgrade preservation
- ADR-0049 - project-plane preserve import and reference policy
- ADR-0050 - harness command structure, workbench authority, and agent persona model
- ADR-0051 - workbench provisioning, branch retention, and Git reconciliation
- ADR-0052 - documentation authority and specification synchronization
- ADR-0053 - Codex agent runtime wiring and delegation parity

## 10. Documentation Synchronization Contract

- Any change to governed behavior, schemas, benches, agent roles/personae,
  workflows, Git/worktree authority, HIL gates, or documentation authority must
  update this specification in the same PR, or record an explicit
  `spec_impact: none` rationale in the PR/ticket.
- Derived `.md` documentation must be updated in the same change when the
  specification changes.
- Validation includes `validate-docs.sh` (metadata, links, nav, mdbook),
  spec-sync checks, unit tests, and adapter/wiring tests.
- `mddocs/AGENTICCORE_SPEC.md` must not contain stale placeholder status for
  implemented adapters or contradictory active/draft status.

## 11. Related Documentation

- [Command Structure ADR](management/governance/decisions/adr-0050-harness-command-structure-workbench-authority.md)
- [Workbench Lifecycle ADR](management/governance/decisions/adr-0051-workbench-provisioning-branch-retention-git-reconciliation.md)
- [Specification Sync ADR](management/governance/decisions/adr-0052-documentation-authority-specification-sync.md)
- [Codex Wiring ADR](management/governance/decisions/adr-0053-codex-agent-runtime-wiring-parity.md)
- [Bench Model](management/architecture/bench/bench-model.md)
- [Task Queue Operations](management/agentic/procedures/task-queue-operations.md)
- [Agent Roster](management/agentic/roster/agent-roster.md)
- [Shared Agent Context](../.core/agents/_context.md)
