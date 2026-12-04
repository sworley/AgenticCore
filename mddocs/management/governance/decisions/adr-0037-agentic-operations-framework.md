---
category: Governance
---

# ADR-0037: Agentic Operations Framework - Capability Maturity Rubric and Agent-Ops Evaluation Surface

**Date:** 2026-11-30
**Status:** accepted
**Supersedes:** -
**Superseded by:** -
**Governed by:** ADR-0035 (forward-only supersede; this is a new decision, not a supersession)

## Context

The Google *Introduction to Agents* whitepaper (Blount, Gulli, Saboo,
Zimmermann, Vuskovic, Nov 2025) frames agentic reliability as an engineering
discipline, not a prompt concern. It defines a **five-level capability
taxonomy** (L0 core-reasoning → L4 self-evolving), resolves the agent into
*Model / Tools / Orchestration*, and argues that
> "success is not found in the initial prompt alone, but in the engineering
> rigor applied to the entire system: robust tool contracts, resilient error
> handling, sophisticated context management, and comprehensive evaluation."

It also calls out **Agent Ops** - the reliability/governance discipline that
sits alongside security - and the anti-pattern of **hardcoding prompts in
code**.

AgenticCore is already aligned on several axes: we ship a Model/Tools/
Orchestration split (`profiles.yaml` wire protocol + MCP servers + lead-engineer/
orchestrator/bounded-context workers), robust tool contracts
(`tool_schema_mode: strict_json`), context-management policies
(`history_policy: preserve_opaque_items`), a **Structured Prompt IR** (which
directly answers the "don't hardcode prompts" anti-pattern), and a
provider-neutral **Canonical Event Log** that encodes the Think→Act→Observe loop.

Two gaps remain:

1. **No shared capability vocabulary.** We have 16 roles with heterogeneous
   capabilities but no formal maturity rubric, so "is this agent L1 or L2?" and
   "what capability is required to add planning?" are answered ad hoc. We also
   have no governance rule for when an agent may *advance* in capability.

2. **No Agent Ops evaluation surface.** We have security hooks and reviewer
   verdict gates, but no quantitative, event-log-derived observability or
   evaluation. Profile selection (`openai-medium` vs `openai-reasoning`) is
   currently a judgment call rather than a data-driven choice, and reliability
   (tool errors, offload rate, reasoning escalation, verification pass rate) is
   not measured.

## Decision

Adopt an **Agentic Operations Framework** comprising two coupled decisions:

### A. Agent Capability Maturity Rubric (L0-L4)

Define a formal, forward-only maturity rubric (adapted from the whitepaper
taxonomy) and use it as a governance artifact. **Two orthogonal axes**:

- **Level (L0-L4)** = capability *technique* (what can it do).
- **Scope** = management/coordination tier (*program | project/task |
  routing-planning | worker*). **Scale is orthogonal to level** - coordinating
  4 vs 16 specialist agents is the same L3 technique; it only changes scope.

| Level | Name | Capability | Scope | Role(s) |
|---|---|---|---|---|
| L0 | Core Reasoning System | Single model call, no tools | worker | (no agent today) |
| L1 | Connected Problem-Solver | Model + tools; single-step think→act→observe; **no planning**; goal decomposed externally | worker | **docs-reviewer**, **code-reviewer**, **ux-engineer** (all single-pass evaluative/authoring) |
| L2 | Strategic Problem-Solver | Model + tools + **planning**: multi-step, intermediate state, verifies outcomes | project/worker | **security-reviewer** (multi-tier + ledger state), **docs-engineer**, **ops-engineer**, **ai-engineer**, **infra-engineer**, **azure-cloud-engineer**, **security-engineer**, **release-engineer**, **attendant**; **hil-assistant** (L2 technique, HIL-directed) |
| L3 | Collaborative Multi-Agent System | Supervisor routes to specialists and reconciles | **program** | **lead-engineer** (sole HIL entry point; sole stateful coordinator; program manager) · **baseline-steward** (program, framework layer) |
| L3 | Collaborative Multi-Agent System | Supervisor routes to specialists and reconciles | **routing-planning** | **orchestrator** (subordinate; read-only; produces `ROUTING_PLAN` only) |
| L4 | Self-Evolving System | Identifies gaps; creates/modifies tools or context strategies | program | none (gated; see ADR follow-up for agent-authored tools) |

**Settled mapping (basis in the harness's own definitions):**

- **`lead-engineer` = L3 / program.** The program manager: gate enforcement +
  program/delivery management + execution guardrails (ADR-0008's responsibility
  clusters), the **sole HIL entry point**, and the **sole stateful coordinator**
  per the bounded-context worker axiom (ADR-0019 D-3). `_meta.yaml`:
  `mode: primary`.
- **`orchestrator` = L3 / routing-planning, subordinate.** The dedicated
  routing-planning subagent (ADR-0008): its sole function is to produce a
  `ROUTING_PLAN` for the lead-engineer to validate and execute; it never invokes
  specialists, never holds state, never touches HIL. `_meta.yaml`:
  `mode: subagent`, `bash: deny`, `edit: deny`. ADR-0008 **explicitly rejected**
  promoting it to co-primary/program scope (HIL interaction-surface must remain
  at one agent; a three-party relay adds four fidelity-failure modes).

- **`baseline-steward` = L3 / program (framework layer).** The framework-steward
  analogue of the lead-engineer: owns/gates the framework release and
  continuous-improvement lifecycle, and **delegates** tactical execution to
  `release-engineer` (and docs/security specialists) while holding the HIL gate
  - it "does not do the work of any specialist directly," which is L3
  coordination. `release-engineer` is its **executor** (L2, tactical mechanical
  work), not a peer owner.

**L1 vs L2 delineation (settled).** The line is: **L1 = single-pass** - model +
tools, no planning, the goal is decomposed by a human (a lead/HIL), it executes
one bounded step and returns. **L2 = strategic** - it produces its own plan,
maintains intermediate state, and verifies its own outcomes across a multi-step
task. The single-pass evaluators (`docs-reviewer`, `code-reviewer`, `ux-engineer`)
are **L1**; `security-reviewer` is **L2** because it runs multi-tier, stateful
(ledger) checks. `hil-assistant` is **L2 technique but HIL-directed**: it can
execute multi-step innovation/COA/POC work, yet Pattern H caps its autonomy
("the HIL drives all work direction; no autonomous task delegation").

**Three axes (kept separate).** The rubric distinguishes **Level** (capability
technique), **Scope** (program / project / routing-planning / worker), and
**Autonomy** (what it may self-direct, already encoded as permission posture and
Pattern A/W/H semantics). "Can plan" (L2) is not the same as "may act
autonomously" - `hil-assistant` is the clearest case.

- **Level progression is a governed decision owned by `lead-engineer`.** An agent
  advances a level only when it satisfies the level's explicit diagnostic
  criteria; roles are re-evaluated on roster change, not silently assumed. The
  "graduate the orchestrator toward program scope" path maps to ADR-0008's
  **behavior-based deprecation** (gap-ticket rate reaches zero across sustained
  sessions before the lead-engineer retires its inline routing).
- The rubric is documented as `mddocs/management/architecture/agent-maturity-rubric.md`.

### B. Agent-Ops Observability + Evaluation Surface

Build an evaluation/observability discipline on top of the Canonical Event Log
(`runtime/events.py`, `schemas/canonical-event-log.schema.json`):

- **Metrics (per bench / per profile, derived from `_scratch/events/*.jsonl`):**
  - tool-call count and tool-result **error rate** (`is_error`)
  - **offload rate** (`offload_ref` present → scratchpad spilling)
  - **reasoning-escalation rate** (`reasoning_control.escalation_on_verification_failure` firing)
  - **verification pass rate** (Prompt IR `verification_criteria` with
    `verdict_on_failure: block` satisfied)
  - per-profile cost/latency bucket (from `profiles.yaml` `reasoning_control`)
- **Eval harness:** `runtime/` replays a canonical event log through each wire
  adapter (openai_chat / openai_responses / bedrock_converse / anthropic_messages)
  and asserts cross-provider semantic equivalence + `verification_criteria`
  satisfaction. This extends the existing cross-profile equivalence tests.
- **Surface:** `model-distribution.sh --review` prints the resolved profile plus
  its Agent-Ops metrics; a new `mddocs/scripts/check-agent-ops.sh` computes and
  reports the metrics from the event log.
- **Cadence and severity (settled):** run **on-demand** (operator invokes
  `--eval` / `--review`, or after a release / profile change) and default to
  **report-only** (advisory) until thresholds/SLIs are agreed; it does not block
  a commit, merge, or release. A **deterministic regression gate** has landed
  (`mddocs/scripts/check-agent-ops-gate.sh`, SH-0050): it replays a committed
  fixture event log and **fails on drift** in the metrics aggregator / canonical
  schema / fixture - regression protection, not live measurement. The
  **threshold-enforcement** CI gate (fail on a breached provisional SLI) remains
  deferred until SLIs are stable.

- **Provisional SLI thresholds (settled, report-only).** Marked provisional and
  recalibrated after the first real data; promoted to a hard gate only once we
  are confident:

  | Metric | Signal | Warn | Alert |
  |---|---|---|---|
  | tool-result error rate | `tool_result.is_error` / tool results | > 10% | > 20% |
  | scratchpad offload rate | `offload_ref` present / events | > 15% | - |
  | reasoning-escalation rate | `escalation_on_verification_failure` fired | > 10% | - |
  | verification pass rate | `verdict_on_failure: block` satisfied | < 90% | - |
  | hard violation rate | invariant/hook trigger (secret-scan, permission) | - | > 0 |

- **Backend-agnostic SLIs (adoption portability).** The metrics derive from the
  **Canonical Event Log** (provider-neutral), not from any provider's wire
  fields, so the *mechanism* is identical across backends. Because the harness is
  already decoupled (`profiles.yaml` wire proto + thin adapters), an adopter can
  run the same harness on a different backend - e.g. OpenAI/ChatGPT via the
  Responses API (`openai-reasoning`: typed `reasoning` items, `strict: true`
  schemas, `preserve_opaque_items`) - by selecting the profile at adoption
  (`adopt.sh --profile openai-reasoning --tool codex`), with no harness change.
  **What varies is the baseline, not the mechanism**: a stronger reasoning model
  (e.g. ChatGPT vs DeepSeek on Chat Completions) will tend to escalate less
  (`reasoning-escalation`) and pass verification more often. Therefore the
  thresholds are **global provisional now**, and are expected to be **calibrated
  per profile / backend** once data exists from multiple backends. The SLI schema
  therefore supports optional **per-profile overrides** (`slis.yaml`, loaded by
  `check-agent-ops.sh --slis` / `runtime.eval.load_slis`); by default none are
  set and the global provisional thresholds apply. To feed back data from a
  **severed adopter repo** without leaking proprietary content, an adopter exports
  the **privacy-safe metrics snapshot** (`check-agent-ops.sh --export`,
  `runtime.eval.export_snapshot`), which carries only aggregate rates/counts per
  `(backend, profile)` - never tool outputs, reasoning, criterion text, session
  IDs, or file paths - and a downstream aggregator uses those to propose
  per-profile thresholds.

This makes `openai-medium` vs `openai-reasoning` (and the `reasoning_control`
effort) a **data-driven** choice, and operationalizes "comprehensive
evaluation" from the whitepaper.

## Consequences

**Positive:**
- Shared capability vocabulary across the roster; agents are described by level,
  not by prose.
- Level progression is governed, not ad hoc - an agent does not silently gain
  planning capability.
- Reliability becomes measurable: tool-error/offload/escalation/verification
  rates surface from the event log we already ship.
- Profile selection becomes data-driven, tying `reasoning_control` to measured
  verification pass rate.
- Directly answers the whitepaper's "comprehensive evaluation" and "Agent Ops"
  requirements; leverages work already on the decouple branch.

**Negative / Trade-offs:**
- The L1/L2 mapping is a judgment call (no benchmarked evidence yet); it must be
  revisited as operational history accumulates.
- The eval harness measures *our* semantics (schema validity, round-trips,
  verification criteria), not real provider quality; it is a contract/conformance
  check, not a task-completion benchmark.
- Adds two more metrics to keep meaningful; thresholds risk becoming stale if not
  periodically recalibrated.

**Neutral:**
- No runtime dependency is added; metrics derive from the Canonical Event Log and
  the existing `runtime/` package.
- The rubric and eval surface are documentation + thin scripts; the agent loop
  remains delegated to the runtime (opencode/codex).

## Implementation Notes

- Rubric: `mddocs/management/architecture/agent-maturity-rubric.md` +
  **required** `maturity_level` (L0-L4) and `scope`
  (program|project|routing-planning|worker) added to each Prompt IR
  (`schemas/prompt-ir.schema.json`), backfilled across all 16
  `.agents/ir/*.yaml`, and enforced fail-closed by
  `tests/test_maturity_rubric.py` (a level/scope change requires an ADR update).
- Eval: extend `runtime/events.py` (event types + schema-validity validator),
  add `runtime/eval.py` (metrics aggregator + report + `verify_schema`), and add
  `mddocs/scripts/check-agent-ops.sh` (+ `.meta.yaml` with
  `allowed_in_adopter_repos: true`). The cross-adapter replay / cross-provider
  semantic-equivalence assertion is covered by the existing
  `tests/test_wire_adapters.py` (it extends those tests, per Decision B); the
  on-demand surface from `eval.py` reports metrics + schema validity, not a
  duplicate replay.
- SLI override: `runtime/eval.py` ships `load_slis()` + `report(per_group=...)`
  and `mddocs/scripts/check-agent-ops.sh --slis <path>` (defaults to
  `./slis.yaml`). Format is documented in `slis.yaml.example` at the repo root;
  a per-group override merges over the global provisional `SLIS` and is
  advisory until promoted to a gate.
- Privacy-safe export: `runtime/eval.py` ships `export_snapshot()` and
  `check-agent-ops.sh --export <path>` produces a **metrics-only** JSON
  (aggregate rates/counts per backend/profile, with denominators) that is safe to
  share from a severed adopter repo for SLI calibration - it never carries tool
  output, reasoning, criterion text, session IDs, or file paths. The feedback
  loop is documented in the Agent-Ops runbook.
- Calibration + contribution: `runtime/calibrate.py` +
  `mddocs/scripts/calibrate-slis.py` (SH-0052) pool export snapshots and emit a
  direction-aware, reviewed `slis.yaml` proposal; the transport is
  **open-source-style** - commit it on a branch off `dev` (see the adopter
  runbook `mddocs/reference.architecture/agent-ops-adopter.md`).
- Baseline capture for code updates: `export-framework.sh` now writes a clean
  `source_commit` (framework commit) into `framework-version.txt`, and
  `mddocs/scripts/framework-gap.sh` (SH-0051) reports the delta from that
  baseline to a chosen ref (default `main`; overridable with `--against <branch>`
  for branch development/testing). This makes the pull + re-adopt delta-aware
  without trying to git-apply across severed trees.
- Deterministic regression gate: `mddocs/scripts/check-agent-ops-gate.sh`
  (SH-0050) replays the committed fixture
  `tests/fixtures/agent-ops/golden-events.jsonl` and fails on drift from
  `tests/fixtures/agent-ops/golden-metrics.json`; mirrored as a fail-closed
  unit test in `tests/test_eval_gate.py`. Wired into `.github/workflows/ci.yml`
  (installs `jsonschema` + `PyYAML`, then runs the gate).
- Event log: write to `_scratch/events/YYYY-MM-DD_<session_id[:8]>.jsonl`
  (per bench; add `_scratch/events/` to `.gitignore` alongside
  `_scratch/sessions/`). Every event carries `session_id`, `backend`, and
  `profile` (added to `schemas/canonical-event-log.schema.json`) so the
  cross-backend A/B is a clean filter. Two new canonical event types carry the
  Decision-B metrics: `verification_eval` (a Prompt IR `verification_criteria`
  evaluated; fields `verification_criterion`, `verdict_on_failure`, `passed`)
  and `hard_violation` (a security/permission invariant triggered; field
  `violation`).
- Surface: `model-distribution.sh --review` prints profile + metrics.
- Tests: `tests/test_eval.py` (metrics from a fixture event log), plus a rubric
  conformance test asserting every role has a `maturity_level`.

## Open Questions (for HIL clarification)

**Settled:** #1 (lead-engineer = L3/program, orchestrator = L3/routing-planning),
#2 (L1 vs L2 delineation: single-pass vs strategic; ux-engineer = L1,
security-reviewer = L2, hil-assistant = L2/HIL-directed), #3 (on-demand first,
report-only; CI gate deferred until SLIs stable), #4 (provisional warn/alert
thresholds set now, marked provisional, recalibrated after first data; SLIs are
backend-agnostic, per-profile calibration expected later), #5 (event log at
`_scratch/events/` per bench, gitignored; each event tagged with `session_id`,
`backend`, `profile` for cross-backend A/B), #6 (`maturity_level` + `scope`
**required** in every Prompt IR (fail-closed), backfilled across all 16 IR files,
enforced by `tests/test_maturity_rubric.py`).

**All Open Questions settled. No open decisions remain.**
