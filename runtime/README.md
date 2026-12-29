# AgenticCore runtime

Thin, provider-neutral translation layer. It does **not** implement an agent loop
(opencode/codex remain the loop). It parameterizes model-family behavior so the
harness is decoupled from any vendor's assumptions.

## 4-layer map

| Layer | Where | What |
|---|---|---|
| Invariant Core Runtime | `.core/`, `PROCESS.md`, hooks | Governance, permission gates, benches. Decoupled from runtime event names via the Canonical Event Log. |
| Structured Prompt IR | `.agents/ir/<role>.yaml` (+ `schemas/prompt-ir.schema.json`) | Semantic blocks: `role_goal`, `hard_constraints`, `workspace_context`, `verification_criteria`, `active_state`. |
| Declarative Model Profiles | `profiles.yaml` (+ `schemas/model-profile.schema.json`) | Behavior axes: `wire_protocol`, `markup_renderer`, `scaffolding_style`, `tool_schema_mode`, `reasoning_control`, `history_policy`. |
| Thin Provider Adapters | `runtime/` | `PromptRenderer` (IR → markdown/xml) + `WireAdapter` (canonical events → provider payload). |

## Modules

- `profile.py` — load/validate `profiles.yaml`; `resolve_profile()` with
  precedence explicit session flag → per-agent `profile:` → `default_profile` →
  fallback (resolver only; not wired to OpenCode/Codex model selection).
- `prompt_ir.py` — `PromptIR` dataclass + JSON-Schema validation.
- `prompt_renderer.py` — `render_prompt(ir, profile)` → markdown or XML, declarative
  or procedural. `render_schema_tools()` enforces `strict_json` (additionalProperties:
  false + complete `required`) or passes through `flexible`.
- `events.py` — `EventLog`, `read_events`, `validate_events`, `offload_oversized`
  (scratchpad spill). Provider-neutral Canonical Event Log.
- `wire.py` — `WireAdapter` base + registry (`get_adapter`/`adapt`).
- `adapters/` — `openai_responses`, `openai_chat`, `bedrock_converse`,
  `anthropic_messages`. The OpenAI-family adapters **preserve opaque reasoning
  items verbatim** across tool turns.

## Profiles

Shipped defaults: `openai-fast`, `openai-medium` (default), `openai-reasoning`,
`bedrock-claude` (legacy compat). These are declarative **behavior axes** for the
harness runtime adapter layer, not a model selector.

Current consumers: `runtime/profile.py` (resolver/tests) and
`model-distribution.sh --review` (prints the resolved profile). OpenCode and Codex
do not read `profiles.yaml` or its wire/markup/reasoning/history axes. The generated
`start-opencode.sh` / `start-codex.sh` scripts record `AGENTICCORE_PROFILE` (from
`adopt.sh --profile <name>` or the adapter default) but do not parse `--profile` or
change the runtime model/provider; configure models in the runtime's own config
(e.g. `opencode.json` / `opencode.json.local` / global OpenCode config, or Codex
config). Per-agent `profile:` in `.agents/_meta.yaml` is a resolver input but is
not currently emitted by `sync-agents.sh` into OpenCode/Codex adapters.
`default_profile` in `profiles.yaml` is used by `runtime/profile.py` resolution
only.

## Tests

```sh
.venv/bin/python3 -m unittest discover -s tests -p "test_*.py"
```
