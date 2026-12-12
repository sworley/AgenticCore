---
category: Governance
---

# ADR-0038: Provider-Agnostic Model Profiles and Thin Wire-Adapter Architecture

**Date:** 2026-11-30
**Status:** accepted

## Context

AgenticCore was originally built around a Claude/Bedrock-centric model backend
and a profile representation that encoded provider/model specifics (the legacy
`.agents/model-profile.yaml` with `strong`/`mid`/`cheap` tier tokens and
`provider/model-*` placeholders). This couples the harness to one provider
family, makes cross-backend adoption ad hoc (e.g. OpenAI/ChatGPT via the
Responses API running under codex), and leaks model-selection logic into core.

We need to decouple the harness from any single provider while preserving all
existing behavior: no existing CLI flag is broken, knobs are additive, and
adoption remains backward compatible.

## Decision

Adopt a **4-layer** architecture where the agent loop stays delegated to the
runtime (opencode/codex). The harness supplies only wire adapters, the Prompt IR,
and profiles - it never provides a competing agent loop.

### Layers

- **Thin wire adapters** (`runtime/adapters/`): `openai_chat`, `openai_responses`,
  `bedrock_converse`, `anthropic_messages`. A thin translation from the canonical
  event log to provider payloads - no agent loop. OpenAI-family adapters enforce
  `preserve_opaque_items` (opaque provider reasoning is never dropped or
  rewritten across tool turns) and `strict: true` tool schemas
  (`additionalProperties: false` with every property in `required`).
- **Structured Prompt IR** (`schemas/prompt-ir.schema.json`, `runtime/prompt_ir.py`):
  applied to all 16 roles; requires `maturity_level` (`L0`-`L4`) and `scope`
  (`program`/`project`/`routing-planning`/`worker`) per ADR-0037.
- **Declarative model profiles** (`profiles.yaml`): single source of truth for
  model-family behavior. `default_profile: openai-medium`; profiles `openai-fast`
  (Chat, low effort), `openai-medium` (Chat, medium), `openai-reasoning`
  (Responses, high effort), `bedrock-claude` (Bedrock Converse). Tier tokens
  renamed `strong`/`mid`/`cheap` -> `reasoning`/`general`/`mechanical`.
- **Resolution precedence** (highest wins): per-session flag -> per-agent
  `profile:` -> `default_profile` -> built-in fallback.

### Boundaries

- **Agent loop is delegated.** The harness never implements its own agent loop.
  Agent-loop behavior stays with the runtime (opencode/codex). Any future
  high-level "agent engine" (e.g. ADR-0037's L4 self-evolving system) is a
  separate, deliberate decision, not a creep into the adapter or profile layer.
- **Opaque provider reasoning is preserved verbatim.** OpenAI-family adapters
  never drop or rewrite provider reasoning items across tool turns
  (`history_policy: preserve_opaque_items`); this is a hard invariant.

### Backward compatibility

No existing CLI flag is broken; knobs are additive. The legacy
`.agents/model-profile.yaml` (`strong`/`mid`/`cheap` tier tokens + provider/model
placeholders) is still honored by `model-distribution.sh --apply/--review/--detect`
via `apply_legacy_tier_tokens` (`strong`->`reasoning`, `mid`->`general`,
`cheap`->`mechanical`). The compat shim is **permanent for now**; revisit when a
versioning policy defines a major-release trigger.

## Consequences

**Positive:**
- Backend-agnostic adoption (`adopt.sh --tool codex --profile openai-reasoning`).
- Data-driven profile selection (ties `reasoning_control` to measured metrics via
  the ADR-0037 Agent-Ops surface).
- Cross-adapter semantic equivalence is testable (`tests/test_wire_adapters.py`).
- No competing-loop coupling to the runtime; the harness stays thin.

**Negative / Trade-offs:**
- A new abstraction layer to maintain.
- The configuration surface grows (`profiles.yaml`, per-agent `profile:`, session
  flags).
- Adopters with custom wiring must understand the precedence chain.

**Neutral:**
- The agent loop remains delegated; behavior is unchanged for existing adopters.

## Implementation Notes

- `runtime/adapters/`, `runtime/prompt_ir.py`, `runtime/profile.py`,
  `runtime/prompt_renderer.py`, `profiles.yaml`, `schemas/prompt-ir.schema.json`,
  `schemas/canonical-event-log.schema.json`.
- Tests: `tests/test_wire_adapters.py`, `tests/test_maturity_rubric.py`,
  `tests/test_prompt_renderer.py`, `tests/test_model_profiles.py`.
- The invariants are enforced by `tests/test_wire_adapters.py` (opaque reasoning,
  strict schemas, cross-adapter equivalence).

## Open Questions (for HIL clarification)

- Q1 **Settled:** the legacy `.agents/model-profile.yaml` compat shim is
  **permanent for now** - revisit when a versioning policy defines a major-release
  trigger.
- Q2 **Settled:** codify the **no-competing-agent-loop** boundary as a hard
  architectural constraint.
